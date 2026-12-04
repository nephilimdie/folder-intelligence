import AppKit
import Combine

/// The "Tidy up" window: a proposal to look at before anything moves, and the history of every
/// change with Undo. Talks to the engine through the search store's private channel.
final class OrganizeStore: ObservableObject {
    enum Tab: String { case organize, talks, history }
    enum Method: String, CaseIterable, Identifiable {
        case type, year, yearMonth = "year_month"
        var id: String { rawValue }
    }

    @Published var tab: Tab = .organize
    @Published var folder: URL?
    @Published var method: Method = .type
    @Published var recursive = false
    @Published var proposal: OrganizeProposal?
    @Published var excluded: Set<String> = []
    @Published var working = false
    @Published var message: String?
    @Published private(set) var lastOperation: String?
    @Published private(set) var operations: [HistoryOperation] = []
    @Published var selectedOperation: HistoryOperation.ID?
    @Published private(set) var moves: [HistoryMove] = []
    // talking with the AI about the folder
    @Published var conversation: [(fromUser: Bool, text: String)] = []
    @Published private(set) var aiJob: String?
    @Published private(set) var aiProgress: EngineJob.Progress?
    /// The file shown in the preview pane (clicked in Now or After).
    @Published var previewed: URL?
    // saved conversations (see OrganizeStore+Talks)
    @Published var talks: [TalkSummary] = []
    @Published var selectedTalk: TalkSummary.ID?
    @Published var talk: Talk?
    var startsNewTalk = false

    let engine: SearchStore
    private var subscriptions = Set<AnyCancellable>()

    init(engine: SearchStore) {
        self.engine = engine
        engine.jobDoneListeners.append { [weak self] job in self?.aiDone(job) }
        engine.$jobs
            .sink { [weak self] jobs in
                guard let self, let id = self.aiJob else { return }
                self.aiProgress = jobs.first { $0.id == id }?.progress ?? self.aiProgress
            }
            .store(in: &subscriptions)
    }

    // MARK: - Talking with the AI

    /// What the folder is for, or what to change: the AI proposes; nothing moves.
    func askAI(_ note: String) {
        let text = note.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let folder, !text.isEmpty, aiJob == nil else { return }
        conversation.append((true, text))
        aiJob = "…"
        aiProgress = nil
        message = nil
        let reset = startsNewTalk
        startsNewTalk = false
        engine.request("organize_ai", ["path": folder.path, "note": text, "recursive": recursive, "reset": reset]) {
            [weak self] result in
            switch result {
            case .success(let reply): self?.aiJob = reply["job"] as? String
            case .failure(let error):
                self?.aiJob = nil
                self?.conversation.append((false, error.message))
            }
        }
    }

    func stopAI() {
        if let aiJob { engine.cancel(aiJob) }
    }

    private func aiDone(_ job: EngineJob) {
        guard job.id == aiJob else { return }
        aiJob = nil
        aiProgress = nil
        if let proposal = job.proposal {
            self.proposal = proposal
            excluded = []
            conversation.append((false, proposal.reply ?? job.text ?? ""))
        } else {
            conversation.append((false, job.error ?? job.text ?? String(localized: "No proposal this time.")))
        }
    }

    var toMove: Int { (proposal?.moves ?? 0) - excluded.count }

    // MARK: - Proposal

    func choose(_ url: URL) {
        let changed = url != folder
        folder = url
        previewed = nil
        if changed {   // another folder: its own conversation, the last one if there is one
            conversation = []
            startsNewTalk = false
            resumeTalk(on: url)
        }
        propose()
    }

    func propose() {
        guard let folder else { return }
        working = true
        message = nil
        lastOperation = nil
        engine.request("organize_plan", ["path": folder.path, "method": method.rawValue, "recursive": recursive]) {
            [weak self] result in
            guard let self else { return }
            self.working = false
            switch result {
            case .success(let reply):
                self.proposal = JSONBridge.decode(OrganizeProposal.self, from: reply)
                self.excluded = []
            case .failure(let error):
                self.proposal = nil
                self.message = error.message
            }
        }
    }

    func toggle(_ move: OrganizeProposal.Move) {
        if excluded.contains(move.src) { excluded.remove(move.src) } else { excluded.insert(move.src) }
    }

    /// A folder's tick: all its files move, or none.
    func toggle(sources all: Set<String>) {
        if all.isSubset(of: excluded) { excluded.subtract(all) } else { excluded.formUnion(all) }
    }

    func apply() {
        guard let proposal else { return }
        working = true
        engine.request("organize_apply", ["plan": proposal.plan, "exclude": Array(excluded)]) { [weak self] result in
            guard let self else { return }
            self.working = false
            self.proposal = nil
            switch result {
            case .success(let reply):
                let moved = reply["moved"] as? Int ?? 0
                let failed = (reply["failed"] as? [[String: Any]])?.count ?? 0
                self.lastOperation = reply["operation"] as? String
                self.message = failed == 0 ? String(localized: "Moved \(moved) files.")
                                           : String(localized: "Moved \(moved) files; \(failed) could not be moved.")
            case .failure(let error):
                self.message = error.message
            }
            self.loadHistory()
        }
    }

    // MARK: - History

    func loadHistory() {
        engine.request("history") { [weak self] result in
            guard case .success(let reply) = result else { return }
            self?.operations = JSONBridge.decode([HistoryOperation].self, from: reply["operations"]) ?? []
        }
    }

    func loadMoves(_ id: String?) {
        moves = []
        guard let id else { return }
        engine.request("history_moves", ["id": id]) { [weak self] result in
            guard case .success(let reply) = result, self?.selectedOperation == id else { return }
            self?.moves = JSONBridge.decode([HistoryMove].self, from: reply["moves"]) ?? []
        }
    }

    func undo(_ id: String) {
        working = true
        engine.request("undo", ["id": id]) { [weak self] result in
            guard let self else { return }
            self.working = false
            switch result {
            case .success(let reply):
                let restored = reply["restored"] as? Int ?? 0
                self.message = String(localized: "Put back \(restored) files where they were.")
                if self.lastOperation == id { self.lastOperation = nil }
            case .failure(let error):
                self.message = error.message
            }
            self.loadHistory()
            self.loadMoves(self.selectedOperation)
        }
    }
}
