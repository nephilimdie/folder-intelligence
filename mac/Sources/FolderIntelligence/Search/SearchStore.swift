import AppKit
import UniformTypeIdentifiers

/// State of the search panel and the menu: what is typed, quick results while typing, the question
/// being answered, the selected frame, the engine's status. Main thread only.
final class SearchStore: ObservableObject {
    @Published var query = "" {
        didSet { if query != oldValue { queryChanged() } }
    }
    @Published var selection: Int?
    @Published private(set) var quickHits: [FileHit] = []
    @Published private(set) var searching = false
    /// The searches of this session, newest first, each with its refinements (see SearchStore+Threads).
    @Published var threads: [SearchThread] = []
    @Published var currentThread: String?
    /// Earlier searches the engine remembers (encrypted), to resume.
    @Published var pastThreads: [ThreadSummary] = []
    @Published private(set) var status: EngineClient.Status = .starting
    @Published private(set) var jobs: [EngineJob] = []
    @Published private(set) var idlePhase = ""
    @Published private(set) var background: BackgroundWork?
    /// The local model: ready, or off with a way to start it.
    lazy var localAI = LocalAI { [weak self] method, params, reply in self?.request(method, params, reply: reply) }
    /// Why background work is not running ("battery", "busy", "chat-active", "off"), when it is not.
    @Published private(set) var idleReason = ""
    @Published private(set) var notice: String?
    @Published private(set) var version = ""
    @Published private(set) var focusRequest = 0
    @Published private(set) var chatModel = ""
    @Published private(set) var modelChoices: [String] = []


    /// A request finished (job, seconds it took): the app may notify when the panel is closed.
    var onJobFinished: (EngineJob, Double) -> Void = { _, _ in }
    /// Opens the "Photos and people" window (on a tab, with a photo to search).
    var openPhotos: (PhotosStore.Tab, URL?) -> Void = { _, _ in }
    /// Opens the "Tidy up" window (proposal or history).
    var openOrganize: (OrganizeStore.Tab) -> Void = { _ in }
    /// Opens the window on the search page (the answer shown in the panel, larger).
    var openWindow: () -> Void = {}
    /// Opens the tray that puts files away.
    var openSorting: () -> Void = {}
    /// Other parts of the app (Photos and people) waiting for their own requests.
    var jobDoneListeners: [(EngineJob) -> Void] = []

    private let engine = EngineClient()
    private var quickWork: DispatchWorkItem?
    private var noticeWork: DispatchWorkItem?

    init() {
        engine.onStatus = { [weak self] status in self?.statusChanged(status) }
        engine.onEvent = { [weak self] name, body in self?.handle(event: name, body: body) }
    }

    // MARK: - Engine

    func start() { engine.start() }

    /// A request for another part of the app, through the same private channel.
    func request(_ method: String, _ params: [String: Any] = [:], reply: @escaping EngineClient.Reply = { _ in }) {
        engine.request(method, params, reply: reply)
    }
    func stop() { engine.stop() }
    func restartEngine() { engine.restart() }
    func requestFocus() { focusRequest += 1 }

    /// The model that understands requests (also used by the terminal chat), and the choices.
    func loadModels() {
        engine.request("models") { [weak self] result in
            guard case .success(let reply) = result else { return }
            self?.chatModel = reply["chat_model"] as? String ?? ""
            self?.modelChoices = reply["choices"] as? [String] ?? []
        }
    }

    /// Saves the choice, then restarts the engine so it loads the new model.
    func setModel(_ model: String) {
        guard model != chatModel else { return }
        engine.request("set_model", ["model": model]) { [weak self] result in
            guard let self, case .success = result else { return }
            self.chatModel = model
            self.engine.restart()
        }
    }

    /// The panel opened: the engine loads the AI model while you type.
    func warm() {
        if isReady { engine.request("warm") }
    }

    // MARK: - What the panel shows

    /// The answer stays on screen while the field still holds its question.
    var showsTurn: Bool {
        guard let turn else { return false }
        return query.trimmingCharacters(in: .whitespacesAndNewlines) == turn.question
    }
    var hits: [FileHit] { showsTurn ? (turn?.hits ?? []) : quickHits }
    var selectedHit: FileHit? {
        guard let selection, hits.indices.contains(selection) else { return nil }
        return hits[selection]
    }
    var confirmation: EngineJob.Confirmation? { showsTurn ? turn?.confirmation : nil }
    var isAnswering: Bool { turn.map { !$0.done } ?? false }
    var runningJobs: [EngineJob] { jobs.filter(\.isRunning) }
    var isWorking: Bool { isAnswering || !runningJobs.isEmpty }
    var isReady: Bool { status == .ready }

    var statusText: String {
        switch status {
        case .starting: return String(localized: "Starting the engine…")
        case .ready: return String(localized: "Ready · local and encrypted")
        case .waiting: return String(localized: "Waiting: the terminal chat is using the index")
        case .paused: return String(localized: "Paused: the terminal chat is open")
        case .failed(let message): return message
        }
    }

    // MARK: - Actions

    func moveSelection(_ step: Int) {
        guard !hits.isEmpty else { selection = nil; return }
        let next = (selection ?? (step > 0 ? -1 : hits.count)) + step
        selection = min(max(next, 0), hits.count - 1)
    }

    /// A new search, or (refine) a question that refines the search on screen.
    func ask(_ text: String? = nil, refine: Bool = false) {
        let question = (text ?? query).trimmingCharacters(in: .whitespacesAndNewlines)
        guard !question.isEmpty else { return }
        let fresh = Turn(question: question)
        if refine, let id = currentThread, let at = threads.firstIndex(where: { $0.id == id }) {
            if threads[at].isWorking {   // the search is still answering: this question waits its turn
                threads[at].pending.append(question)
                return
            }
            threads[at].turns.append(fresh)
        } else {
            let thread = SearchThread(id: UUID().uuidString, turns: [fresh])
            threads.insert(thread, at: 0)
            currentThread = thread.id
        }
        if query != question { query = question }
        quickWork?.cancel()
        selection = nil
        start(fresh)
    }

    /// Sends a question now, or shows why it waits (the engine is starting or busy).
    func start(_ asked: Turn) {
        if isReady {
            send(asked)
        } else {
            update(asked.id) { $0.progress = EngineJob.Progress(phase: nil, done: nil, total: nil, fraction: nil,
                                                                message: self.statusText) }
        }
    }

    /// The question leaves for the engine with its search's id: the engine answers in that search's session.
    private func send(_ asked: Turn) {
        let thread = threads.first { $0.turns.contains { $0.id == asked.id } }?.id ?? ""
        let withoutAI = localAI.isOff
        update(asked.id) { $0.withoutAI = withoutAI }
        engine.request("ask", ["text": asked.question, "thread": thread]) { [weak self] result in
            guard let self else { return }
            switch result {
            case .success(let reply): self.update(asked.id) { $0.jobId = reply["job"] as? String }
            case .failure(let error): self.update(asked.id) { $0.done = true; $0.error = error.message }
            }
        }
    }

    /// Yes / no to the question shown with the answer: the engine continues on the same session.
    func answer(_ yes: Bool) {
        guard let jobId = turn?.jobId, let current = turn?.id else { return }
        update(current) { $0.done = false; $0.progress = nil }
        engine.request("answer", ["job": jobId, "yes": yes]) { [weak self] result in
            guard let self else { return }
            switch result {
            case .success(let reply): self.update(current) { $0.jobId = reply["job"] as? String }
            case .failure(let error): self.fail(current, error.message)
            }
        }
    }

    func cancel(_ jobId: String? = nil) {
        guard let id = jobId ?? turn?.jobId else { return }
        engine.request("cancel", ["job": id])
    }

    /// A file dropped on the panel or sent from Finder's Services menu.
    func handleDropped(_ urls: [URL]) {
        guard let url = urls.first else { return }
        var isFolder: ObjCBool = false
        FileManager.default.fileExists(atPath: url.path, isDirectory: &isFolder)
        if isFolder.boolValue {
            query = String(localized: "search in \"\(url.path)\" ")
            requestFocus()
        } else if UTType(filenameExtension: url.pathExtension)?.conforms(to: .image) == true {
            openPhotos(.search, url)   // a photo: where it is, its copies and crops, or a piece of it
        } else {
            query = "\"\(url.path)\" "
            requestFocus()
        }
    }

    // MARK: - Engine events

    private func handle(event: String, body: [String: Any]) {
        switch event {
        case "ready":
            version = body["version"] as? String ?? ""
            loadModels()
        case "jobs":
            jobs = JSONBridge.decode([EngineJob].self, from: body["jobs"]) ?? jobs
            idlePhase = (body["idle"] as? [String: Any])?["phase"] as? String ?? ""
            idleReason = (body["idle"] as? [String: Any])?["reason"] as? String ?? ""
            let work = JSONBridge.decode(BackgroundWork.self, from: body["background"])
            if work != background { background = work }
            followProgress()
        case "job_done":
            guard let job = JSONBridge.decode(EngineJob.self, from: body["job"]) else { return }
            if let asked = turn(ofJob: job.id) {
                let withoutAI = localAI.isOff   // the state may arrive after the question left
                update(asked.id) { $0.job = job; $0.done = true; $0.progress = nil; $0.withoutAI = $0.withoutAI || withoutAI }
                if asked.id == turn?.id && showsTurn && !(job.results?.items.isEmpty ?? true) { selection = 0 }
                threadFinished(job.id)
            }
            onJobFinished(job, job.elapsedS ?? 0)
            jobDoneListeners.forEach { $0(job) }
        case "ai":
            localAI.update(body)
        case "notice":
            show(notice: body["text"] as? String)
        default:
            break
        }
    }

    private func statusChanged(_ status: EngineClient.Status) {
        self.status = status
        if status == .ready && !query.isEmpty { queryChanged() }   // text typed while it was starting
        if status == .ready { loadPastThreads() }
        for waiting in threads.flatMap(\.turns) where !waiting.done {
            if waiting.jobId == nil {   // asked before the engine was ready: it goes now, or keeps waiting
                if status == .ready {
                    send(waiting)
                } else if case .failed = status {
                    fail(waiting.id, statusText)
                } else {
                    update(waiting.id) { $0.progress = EngineJob.Progress(phase: nil, done: nil, total: nil,
                                                                          fraction: nil, message: self.statusText) }
                }
            } else if status != .ready && status != .starting {
                fail(waiting.id, statusText)
            }
        }
    }

    private func fail(_ id: UUID, _ message: String) {
        update(id) { $0.done = true; $0.error = message }
    }

    private func show(notice text: String?) {
        notice = text
        noticeWork?.cancel()
        let work = DispatchWorkItem { [weak self] in self?.notice = nil }
        noticeWork = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 10, execute: work)
    }

    /// Results while typing, from the index only (no AI model): only the latest text counts.
    private func queryChanged() {
        selection = nil
        quickWork?.cancel()
        let text = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !showsTurn else { return }
        guard text.count >= 2, isReady else {
            quickHits = []
            searching = false
            return
        }
        searching = true
        let work = DispatchWorkItem { [weak self] in
            self?.engine.request("quick", ["text": text]) { result in
                guard let self, self.query.trimmingCharacters(in: .whitespacesAndNewlines) == text else { return }
                guard case .success(let reply) = result, (reply["stale"] as? Bool) != true else {
                    if case .failure = result { self.searching = false }
                    return
                }
                self.searching = false
                self.quickHits = JSONBridge.decode([FileHit].self, from: reply["items"]) ?? []
            }
        }
        quickWork = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.16, execute: work)
    }
}
