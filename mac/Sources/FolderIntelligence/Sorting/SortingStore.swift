import AppKit
import Combine

/// The tray that puts files away: each file (dropped, or arrived in a watched folder) gets a proposal
/// from the engine, one at a time; it moves only when you pick a folder, and Undo puts it back.
final class SortingStore: ObservableObject {
    private static let watchedKey = "watchedInboxes"

    @Published private(set) var arrivals: [Arrival] = []
    @Published private(set) var watched: [URL]
    /// The file shown in the preview pane (clicked on the tray or in the arrivals pop-up).
    @Published var previewed: URL?
    /// A proposal is ready for a file that arrived on its own: the app may tell you (window closed).
    var onProposal: (Arrival) -> Void = { _ in }

    private let engine: SearchStore
    private let watcher = InboxWatcher()
    private var subscriptions = Set<AnyCancellable>()

    init(engine: SearchStore) {
        self.engine = engine
        let saved = UserDefaults.standard.stringArray(forKey: Self.watchedKey) ?? []
        watched = saved.map { URL(fileURLWithPath: $0, isDirectory: true) }
            .filter { FileManager.default.fileExists(atPath: $0.path) }
        watcher.onArrival = { [weak self] url, folder in self?.add(url, from: folder) }
        watcher.watch(watched)
        engine.jobDoneListeners.append { [weak self] job in self?.jobDone(job) }
        engine.$jobs
            .sink { [weak self] jobs in self?.update(progress: jobs) }
            .store(in: &subscriptions)
        engine.$status
            .sink { [weak self] status in if status == .ready { DispatchQueue.main.async { self?.next() } } }
            .store(in: &subscriptions)
    }

    /// Files waiting for you (a proposal ready, not moved yet): the Dock badge.
    var waitingCount: Int { arrivals.filter { $0.state == .ready }.count }

    // MARK: - Files in

    func add(_ urls: [URL]) {
        for url in urls where !url.hasDirectoryPath { add(url, from: nil) }
    }

    private func add(_ url: URL, from folder: URL?) {
        guard !arrivals.contains(where: { $0.url == url && !$0.isDone }) else { return }
        watcher.ignore(url)
        arrivals.insert(Arrival(url: url, watchedFolder: folder), at: 0)
        next()
    }

    /// One proposal at a time: the AI is not asked about thirty downloads at once.
    private func next() {
        guard engine.status == .ready, !arrivals.contains(where: { $0.jobId != nil || $0.state == .thinking(job: nil) }),
              let index = arrivals.lastIndex(where: { $0.state == .waiting }) else { return }
        let id = arrivals[index].id
        arrivals[index].state = .thinking(job: nil)
        engine.request("place_suggest", ["path": arrivals[index].url.path]) { [weak self] result in
            guard let self, let at = self.index(of: id) else { return }
            switch result {
            case .success(let reply): self.arrivals[at].state = .thinking(job: reply["job"] as? String)
            case .failure(let error):
                self.arrivals[at].state = .failed(error.message)
                self.next()
            }
        }
    }

    private func jobDone(_ job: EngineJob) {
        guard let at = arrivals.firstIndex(where: { $0.jobId == job.id }) else { return }
        arrivals[at].progress = nil
        if let placement = job.placement {
            arrivals[at].choices = placement.choices
            arrivals[at].companions = placement.companions ?? []
            arrivals[at].state = .ready
            if arrivals[at].watchedFolder != nil { onProposal(arrivals[at]) }
        } else {
            arrivals[at].state = .failed(job.error ?? job.text ?? String(localized: "No proposal this time."))
        }
        next()
    }

    private func update(progress jobs: [EngineJob]) {
        for at in arrivals.indices {
            guard let id = arrivals[at].jobId, let live = jobs.first(where: { $0.id == id }) else { continue }
            if arrivals[at].progress != live.progress { arrivals[at].progress = live.progress }
        }
    }

    // MARK: - Your choice

    func move(_ arrival: Arrival, to folder: URL) {
        guard let at = index(of: arrival.id) else { return }
        arrivals[at].state = .moving
        engine.request("place_apply", ["path": arrival.url.path, "folder": folder.path]) { [weak self] result in
            guard let self, let at = self.index(of: arrival.id) else { return }
            switch result {
            case .success(let reply):
                let path = reply["path"] as? String ?? folder.appendingPathComponent(arrival.url.lastPathComponent).path
                self.arrivals[at].state = .moved(to: URL(fileURLWithPath: path), operation: reply["operation"] as? String)
                self.followCompanions(of: arrival, into: folder)
            case .failure(let error):
                self.arrivals[at].state = .failed(error.message)
            }
        }
    }

    /// Front and back go together: once one side is moved, the other proposes the same folder first.
    private func followCompanions(of moved: Arrival, into folder: URL) {
        for at in arrivals.indices where arrivals[at].id != moved.id && arrivals[at].state == .ready {
            let other = arrivals[at]
            guard moved.companions.contains(other.url.path) || other.companions.contains(moved.url.path) else { continue }
            let first = PlaceChoice.together(with: moved.url.lastPathComponent, in: folder)
            arrivals[at].choices = [first] + other.choices.filter { $0.folder != folder.path }
        }
    }

    /// The proposal you trust most, from a notification's button.
    func moveToFirstChoice(_ id: UUID) {
        guard let arrival = arrivals.first(where: { $0.id == id }), arrival.state == .ready,
              let first = arrival.choices.first else { return }
        move(arrival, to: first.url)
    }

    /// A folder of your own, from the standard Mac picker (you can make a new one there).
    func chooseFolder(for arrival: Arrival) {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.canCreateDirectories = true
        panel.prompt = String(localized: "Move Here")
        panel.message = String(localized: "Where should “\(arrival.url.lastPathComponent)” go?")
        panel.directoryURL = arrival.choices.first?.url.deletingLastPathComponent()
        guard panel.runModal() == .OK, let folder = panel.url else { return }
        move(arrival, to: folder)
    }

    func undo(_ arrival: Arrival) {
        guard case .moved(_, let operation?) = arrival.state, let at = index(of: arrival.id) else { return }
        arrivals[at].state = .moving
        engine.request("undo", ["id": operation]) { [weak self] result in
            guard let self, let at = self.index(of: arrival.id) else { return }
            switch result {
            case .success: self.arrivals[at].state = .ready
            case .failure(let error): self.arrivals[at].state = .failed(error.message)
            }
        }
    }

    /// Leaves the file where it is and takes it off the tray.
    func dismiss(_ arrival: Arrival) {
        if let job = arrival.jobId { engine.cancel(job) }
        arrivals.removeAll { $0.id == arrival.id }
        next()
    }

    func clearDone() { arrivals.removeAll(where: \.isDone) }

    // MARK: - Watched folders

    func watch(_ folder: URL) {
        guard !watched.contains(folder) else { return }
        watched.append(folder)
        watchedChanged()
    }

    func unwatch(_ folder: URL) {
        watched.removeAll { $0 == folder }
        watchedChanged()
    }

    func chooseWatchedFolder() {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.prompt = String(localized: "Watch")
        panel.message = String(localized: "New files in this folder will get a proposal of where to put them.")
        panel.directoryURL = FileManager.default.urls(for: .downloadsDirectory, in: .userDomainMask).first
        guard panel.runModal() == .OK, let folder = panel.url else { return }
        watch(folder)
    }

    private func watchedChanged() {
        UserDefaults.standard.set(watched.map(\.path), forKey: Self.watchedKey)
        watcher.watch(watched)
    }

    private func index(of id: UUID) -> Int? { arrivals.firstIndex { $0.id == id } }
}
