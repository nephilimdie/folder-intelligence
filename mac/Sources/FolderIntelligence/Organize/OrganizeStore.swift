import AppKit

/// The "Tidy up" window: a proposal to look at before anything moves, and the history of every
/// change with Undo. Talks to the engine through the search store's private channel.
final class OrganizeStore: ObservableObject {
    enum Tab: String { case organize, history }
    enum Method: String, CaseIterable, Identifiable {
        case type, year, yearMonth = "year_month"
        var id: String { rawValue }
    }

    @Published var tab: Tab = .organize
    @Published var folder: URL?
    @Published var method: Method = .type
    @Published var recursive = false
    @Published private(set) var proposal: OrganizeProposal?
    @Published var excluded: Set<String> = []
    @Published private(set) var working = false
    @Published private(set) var message: String?
    @Published private(set) var lastOperation: String?
    @Published private(set) var operations: [HistoryOperation] = []
    @Published var selectedOperation: HistoryOperation.ID?
    @Published private(set) var moves: [HistoryMove] = []

    private let engine: SearchStore

    init(engine: SearchStore) {
        self.engine = engine
    }

    var toMove: Int { (proposal?.moves ?? 0) - excluded.count }

    // MARK: - Proposal

    func choose(_ url: URL) {
        folder = url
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

    func toggle(_ destination: OrganizeProposal.Destination) {
        let all = Set(destination.files.map(\.src))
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
