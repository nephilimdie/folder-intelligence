import AppKit

/// Whether the local model can answer. When Ollama is off (after a reboot, a crash) the app says so
/// in the sidebar and offers to start it, instead of answering "I didn't understand" or thinking forever.
final class LocalAI: ObservableObject {
    typealias Request = (String, [String: Any], @escaping EngineClient.Reply) -> Void

    @Published private(set) var status: LocalAIStatus?
    @Published private(set) var starting = false
    private let request: Request

    init(request: @escaping Request) {
        self.request = request
    }

    var isOff: Bool { status?.isOff ?? false }

    /// Ollama can be started from here when it is the engine that is off and it is installed.
    var canStart: Bool { status?.engine == "ollama" && Self.ollamaApp != nil }

    /// The engine's "ai" event, or its reply to a check.
    func update(_ body: [String: Any]) {
        guard let fresh = JSONBridge.decode(LocalAIStatus.self, from: body) else { return }
        if fresh != status { status = fresh }
        if !fresh.isOff { starting = false }
    }

    func startOllama() {
        guard let app = Self.ollamaApp, !starting else { return }
        starting = true
        let configuration = NSWorkspace.OpenConfiguration()
        configuration.activates = false
        NSWorkspace.shared.openApplication(at: app, configuration: configuration) { [weak self] _, error in
            DispatchQueue.main.async {
                if error != nil { self?.starting = false } else { self?.check(tries: 15) }
            }
        }
    }

    /// Asks the engine again every 2 s while Ollama starts (loading can take a few seconds).
    private func check(tries: Int) {
        guard tries > 0 else { starting = false; return }
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { [weak self] in
            self?.request("ai_status", ["fresh": true]) { result in
                guard let self else { return }
                if case .success(let reply) = result { self.update(reply) }
                if self.isOff { self.check(tries: tries - 1) }
            }
        }
    }

    private static var ollamaApp: URL? {
        NSWorkspace.shared.urlForApplication(withBundleIdentifier: "com.electron.ollama")
            ?? [URL(fileURLWithPath: "/Applications/Ollama.app")].first { FileManager.default.fileExists(atPath: $0.path) }
    }
}
