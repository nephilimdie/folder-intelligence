import Foundation

/// Where the engine lives and how it is started. The build script bakes the project's
/// `.venv/bin/folder-intelligence` into Info.plist (FIEngineCommand); Settings can override it.
enum EngineLocator {
    static let defaultsKey = "enginePath"

    static var bakedCommand: String? {
        Bundle.main.object(forInfoDictionaryKey: "FIEngineCommand") as? String
    }

    static func command() -> String? {
        let custom = UserDefaults.standard.string(forKey: defaultsKey) ?? ""
        for candidate in [custom, bakedCommand ?? ""] {
            let path = (candidate.trimmingCharacters(in: .whitespaces) as NSString).expandingTildeInPath
            if !path.isEmpty && FileManager.default.isExecutableFile(atPath: path) {
                return path
            }
        }
        return nil
    }

    /// The session's folder, as in the terminal chat: searches without a folder still look everywhere,
    /// this one only adds file names that are not indexed yet.
    static var workingFolder: String {
        let downloads = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Downloads")
        return FileManager.default.fileExists(atPath: downloads.path) ? downloads.path : NSHomeDirectory()
    }

    /// The engine answers in the app's language.
    static var language: String {
        (Bundle.main.preferredLocalizations.first ?? "en").hasPrefix("it") ? "it" : "en"
    }

    /// Apps opened from Finder get a minimal PATH: the engine needs Homebrew tools (llama.cpp, ollama).
    static func environment() -> [String: String] {
        var env = ProcessInfo.processInfo.environment
        let extra = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        env["PATH"] = extra + ":" + (env["PATH"] ?? "")
        env["PYTHONUNBUFFERED"] = "1"
        // the app stays open all day: free the AI model's memory (~10 GB) after 3 idle minutes
        env["FI_LLAMA_IDLE"] = env["FI_LLAMA_IDLE"] ?? "180"
        return env
    }

    static var logURL: URL {
        FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/Logs/Folder Intelligence/engine.log")
    }

    /// The engine's messages (standard error) for this run only, readable by this user only.
    static func logHandle() -> FileHandle? {
        let fm = FileManager.default
        try? fm.createDirectory(at: logURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        fm.createFile(atPath: logURL.path, contents: nil, attributes: [.posixPermissions: 0o600])
        return try? FileHandle(forWritingTo: logURL)
    }
}
