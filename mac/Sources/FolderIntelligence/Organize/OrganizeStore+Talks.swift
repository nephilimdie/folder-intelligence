import Foundation

/// The saved conversations: resume the last one on a folder, browse them, reopen an old proposal.
extension OrganizeStore {
    /// The last conversation on the chosen folder comes back, so you continue where you left off.
    func resumeTalk(on folder: URL) {
        engine.request("organize_talk", ["path": folder.path]) { [weak self] result in
            guard let self, self.folder == folder, case .success(let reply) = result else { return }
            let talk = JSONBridge.decode(Talk.self, from: reply["talk"])
            self.conversation = talk?.messages.map { ($0.fromUser, $0.content) } ?? []
        }
    }

    /// Starts over on this folder: the old conversation stays in the history.
    func newConversation() {
        conversation = []
        startsNewTalk = true
    }

    func loadTalks() {
        engine.request("organize_talks") { [weak self] result in
            guard case .success(let reply) = result else { return }
            self?.talks = JSONBridge.decode([TalkSummary].self, from: reply["talks"]) ?? []
        }
    }

    func loadTalk(_ id: String?) {
        talk = nil
        guard let id else { return }
        engine.request("organize_talk", ["id": id]) { [weak self] result in
            guard let self, self.selectedTalk == id, case .success(let reply) = result else { return }
            self.talk = JSONBridge.decode(Talk.self, from: reply["talk"])
        }
    }

    /// An old proposal, as it was (files that are no longer there are left out): look, untick, move.
    func reopen(_ proposalId: String) {
        guard let talk else { return }
        working = true
        message = nil
        tab = .organize
        folder = URL(fileURLWithPath: talk.root, isDirectory: true)
        conversation = talk.messages.map { ($0.fromUser, $0.content) }
        engine.request("organize_reopen", ["proposal": proposalId]) { [weak self] result in
            guard let self else { return }
            self.working = false
            switch result {
            case .success(let reply):
                self.proposal = JSONBridge.decode(OrganizeProposal.self, from: reply)
                self.excluded = []
                if let gone = self.proposal?.gone, gone > 0 {
                    self.message = String(localized: "\(gone) files of this proposal are no longer where they were.")
                }
            case .failure(let error):
                self.message = error.message
            }
        }
    }

    func deleteTalk(_ id: String) {
        engine.request("organize_talk_delete", ["id": id]) { [weak self] _ in
            guard let self else { return }
            if self.selectedTalk == id { self.selectedTalk = nil }
            self.loadTalks()
        }
    }
}
