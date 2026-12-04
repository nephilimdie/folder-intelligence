import Foundation

/// Talks to the Python engine, started as this app's child process: one JSON object per line on
/// its standard input (requests) and standard output (replies and events). No network port.
/// Everything here runs on the main thread.
final class EngineClient {
    typealias Reply = (Result<[String: Any], EngineError>) -> Void

    enum Status: Equatable {
        case starting, ready, waiting, paused
        case failed(String)
    }

    struct EngineError: Error {
        let message: String
    }

    var onEvent: (String, [String: Any]) -> Void = { _, _ in }
    var onStatus: (Status) -> Void = { _ in }

    private(set) var status: Status = .starting {
        didSet { if status != oldValue { onStatus(status) } }
    }

    private var process: Process?
    private var input: FileHandle?
    private var buffer = Data()
    private var nextId = 1
    private var replies: [Int: Reply] = [:]
    private var stopping = false
    private var failures = 0

    // MARK: - Lifecycle

    func start() {
        stopping = false
        guard process == nil else { return }
        guard let command = EngineLocator.command() else {
            status = .failed(String(localized: "Engine not found. Set its path in Settings."))
            return
        }
        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: command)
        proc.arguments = ["--app", "--lang", EngineLocator.language, EngineLocator.workingFolder]
        proc.environment = EngineLocator.environment()
        let toEngine = Pipe()
        let fromEngine = Pipe()
        proc.standardInput = toEngine
        proc.standardOutput = fromEngine
        proc.standardError = EngineLocator.logHandle() ?? FileHandle.nullDevice
        fromEngine.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            if data.isEmpty { handle.readabilityHandler = nil }
            DispatchQueue.main.async { self?.consume(data) }
        }
        proc.terminationHandler = { [weak self] finished in
            let code = finished.terminationStatus
            DispatchQueue.main.async { self?.terminated(code: code) }
        }
        do {
            try proc.run()
        } catch {
            status = .failed(error.localizedDescription)
            return
        }
        process = proc
        input = toEngine.fileHandleForWriting
        status = .starting
    }

    /// Asks the engine to finish and save; after a few seconds sends SIGTERM (it still saves).
    func stop() {
        stopping = true
        guard let proc = process else { return }
        if let input {
            try? input.write(contentsOf: Data("{\"id\":0,\"method\":\"shutdown\"}\n".utf8))
            try? input.close()
        }
        let deadline = Date().addingTimeInterval(4)
        while proc.isRunning && Date() < deadline {
            Thread.sleep(forTimeInterval: 0.05)
        }
        if proc.isRunning { proc.terminate() }
        process = nil
        input = nil
    }

    func restart() {
        stop()
        failures = 0
        start()
    }

    // MARK: - Requests

    func request(_ method: String, _ params: [String: Any] = [:], reply: @escaping Reply = { _ in }) {
        guard let input, status != .waiting else {
            reply(.failure(EngineError(message: String(localized: "The engine is not ready yet."))))
            return
        }
        let id = nextId
        nextId += 1
        let message: [String: Any] = ["id": id, "method": method, "params": params]
        guard var data = try? JSONSerialization.data(withJSONObject: message) else {
            reply(.failure(EngineError(message: "invalid request")))
            return
        }
        data.append(0x0A)
        replies[id] = reply
        do {
            try input.write(contentsOf: data)
        } catch {
            replies[id] = nil
            reply(.failure(EngineError(message: error.localizedDescription)))
        }
    }

    // MARK: - Reading

    private func consume(_ data: Data) {
        buffer.append(data)
        while let newline = buffer.firstIndex(of: 0x0A) {
            let line = buffer.subdata(in: buffer.startIndex..<newline)
            buffer = buffer.subdata(in: buffer.index(after: newline)..<buffer.endIndex)
            handle(line)
        }
    }

    private func handle(_ line: Data) {
        guard let message = (try? JSONSerialization.jsonObject(with: line)) as? [String: Any] else { return }
        if let event = message["event"] as? String {
            switch event {
            case "ready":
                failures = 0
                status = .ready
            case "waiting":
                status = .waiting
            case "yield":
                status = .paused
            default:
                break
            }
            onEvent(event, message)
            return
        }
        guard let id = message["id"] as? Int, let reply = replies.removeValue(forKey: id) else { return }
        if let error = message["error"] as? [String: Any] {
            reply(.failure(EngineError(message: EngineMessage.human(error["message"] as? String ?? "?"))))
        } else {
            reply(.success(message["result"] as? [String: Any] ?? [:]))
        }
    }

    private func terminated(code: Int32) {
        process = nil
        input = nil
        buffer.removeAll()
        let pending = replies
        replies.removeAll()
        for reply in pending.values {
            reply(.failure(EngineError(message: String(localized: "The engine stopped."))))
        }
        guard !stopping else { return }
        if status == .paused {
            // the terminal chat took the index: start again and wait for our turn
            DispatchQueue.main.asyncAfter(deadline: .now() + 3) { [weak self] in self?.start() }
            return
        }
        failures += 1
        status = .failed(String(localized: "The engine stopped (code \(code)). See the log in Settings."))
        guard failures <= 5 else { return }
        let delay = min(30.0, pow(2.0, Double(failures)))
        DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self] in self?.start() }
    }
}
