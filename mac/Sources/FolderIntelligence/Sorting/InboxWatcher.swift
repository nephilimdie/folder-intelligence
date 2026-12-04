import CoreServices
import Foundation

/// Watches folders such as Downloads for files that arrive (created, downloaded, copied or moved in),
/// only at their top level, and reports each one once its size stops changing. Files still being
/// downloaded (.download, .crdownload, .part) and hidden files are ignored.
final class InboxWatcher {
    var onArrival: (URL, URL) -> Void = { _, _ in }   // file, watched folder

    private static let partial: Set<String> = ["download", "crdownload", "part", "partial", "tmp", "opdownload"]
    private static let settleSeconds = 2.0
    private var stream: FSEventStreamRef?
    private var folders: [URL] = []
    private var sizes: [URL: Int] = [:]   // waiting to settle: the last size seen
    private var reported: Set<URL> = []

    /// A file that must not be proposed again (put back by Undo, or already in the tray).
    func ignore(_ url: URL) { reported.insert(url.standardizedFileURL) }

    func watch(_ folders: [URL]) {
        stop()
        self.folders = folders.map(\.standardizedFileURL)
        guard !folders.isEmpty else { return }
        var context = FSEventStreamContext(version: 0, info: Unmanaged.passUnretained(self).toOpaque(),
                                           retain: nil, release: nil, copyDescription: nil)
        let callback: FSEventStreamCallback = { _, info, count, paths, flags, _ in
            guard let info else { return }
            let watcher = Unmanaged<InboxWatcher>.fromOpaque(info).takeUnretainedValue()
            let list = unsafeBitCast(paths, to: NSArray.self) as? [String] ?? []
            for index in 0..<min(count, list.count) { watcher.changed(list[index], flags: flags[index]) }
        }
        let flags = kFSEventStreamCreateFlagFileEvents | kFSEventStreamCreateFlagUseCFTypes
        guard let stream = FSEventStreamCreate(nil, callback, &context, self.folders.map(\.path) as CFArray,
                                               FSEventStreamEventId(kFSEventStreamEventIdSinceNow), 1.0,
                                               FSEventStreamCreateFlags(flags)) else { return }
        FSEventStreamSetDispatchQueue(stream, .main)
        FSEventStreamStart(stream)
        self.stream = stream
    }

    func stop() {
        guard let stream else { return }
        FSEventStreamStop(stream)
        FSEventStreamInvalidate(stream)
        FSEventStreamRelease(stream)
        self.stream = nil
    }

    deinit { stop() }

    private func changed(_ path: String, flags: FSEventStreamEventFlags) {
        let arrived = flags & FSEventStreamEventFlags(kFSEventStreamEventFlagItemCreated
                                                       | kFSEventStreamEventFlagItemRenamed) != 0
        let isFile = flags & FSEventStreamEventFlags(kFSEventStreamEventFlagItemIsFile) != 0
        let url = URL(fileURLWithPath: path).standardizedFileURL
        guard arrived, isFile, folders.contains(url.deletingLastPathComponent()),
              !url.lastPathComponent.hasPrefix("."), !Self.partial.contains(url.pathExtension.lowercased()),
              !reported.contains(url), sizes[url] == nil, let size = Self.size(of: url) else { return }
        sizes[url] = size
        settle(url)
    }

    /// Reports the file once its size is the same two checks in a row (the download is over).
    private func settle(_ url: URL) {
        DispatchQueue.main.asyncAfter(deadline: .now() + Self.settleSeconds) { [weak self] in
            guard let self, let last = self.sizes[url] else { return }
            guard let size = Self.size(of: url) else {
                self.sizes[url] = nil   // gone (moved away, renamed again)
                return
            }
            if size != last || Self.age(of: url) < Self.settleSeconds {   // still being written
                self.sizes[url] = size
                self.settle(url)
                return
            }
            self.sizes[url] = nil
            self.reported.insert(url)
            if let folder = self.folders.first(where: { $0 == url.deletingLastPathComponent() }) {
                self.onArrival(url, folder)
            }
        }
    }

    // straight from the disk each time (a URL keeps the values it read once)
    private static func attributes(of url: URL) -> [FileAttributeKey: Any]? {
        try? FileManager.default.attributesOfItem(atPath: url.path)
    }

    private static func age(of url: URL) -> TimeInterval {
        (attributes(of: url)?[.modificationDate] as? Date).map { -$0.timeIntervalSinceNow } ?? .infinity
    }

    private static func size(of url: URL) -> Int? {
        guard let attributes = attributes(of: url), attributes[.type] as? FileAttributeType == .typeRegular
        else { return nil }
        return (attributes[.size] as? NSNumber)?.intValue ?? 0
    }
}
