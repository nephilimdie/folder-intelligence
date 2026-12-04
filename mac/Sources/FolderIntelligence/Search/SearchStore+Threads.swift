import Foundation

/// The searches as threads: the one on screen, the others working in the background, the earlier
/// ones the engine remembers; a question goes to the thread it belongs to.
extension SearchStore {
    /// The search on screen.
    var thread: SearchThread? { threads.first { $0.id == currentThread } }

    /// Its latest question and answer (what the quick panel shows).
    var turn: Turn? { thread?.last }

    func update(_ id: UUID, _ change: (inout Turn) -> Void) {
        for t in threads.indices {
            if let at = threads[t].turns.firstIndex(where: { $0.id == id }) {
                change(&threads[t].turns[at])
                return
            }
        }
    }

    func turn(ofJob job: String) -> Turn? {
        threads.lazy.flatMap(\.turns).first { $0.jobId == job }
    }

    /// Live progress for every question still working, in any search.
    func followProgress() {
        for working in threads.flatMap(\.turns) where !working.done {
            guard let id = working.jobId, let live = jobs.first(where: { $0.id == id }),
                  live.progress != working.progress else { continue }
            update(working.id) { $0.progress = live.progress }
        }
    }

    /// A question finished: a resumed search asks its next one; the list of earlier searches refreshes.
    func threadFinished(_ job: String) {
        if let t = threads.firstIndex(where: { $0.turns.contains { $0.jobId == job } }), !threads[t].pending.isEmpty {
            let next = Turn(question: threads[t].pending.removeFirst())
            threads[t].turns.append(next)
            start(next)
        }
        loadPastThreads()
    }

    func loadPastThreads() {
        request("search_threads") { [weak self] result in
            guard let self, case .success(let reply) = result else { return }
            self.pastThreads = JSONBridge.decode([ThreadSummary].self, from: reply["threads"]) ?? []
        }
    }

    /// Back to the empty page, to start a new search.
    func newSearch() {
        currentThread = nil
        query = ""
    }

    func open(_ id: String) {
        currentThread = id
        if let title = thread?.last?.question { query = title }
    }

    /// An earlier search, asked again in the background with its refinements, one after the other.
    func resume(_ summary: ThreadSummary) {
        if threads.contains(where: { $0.id == summary.id }) { return open(summary.id) }
        guard let first = summary.questions.first else { return }
        let fresh = Turn(question: first)
        threads.insert(SearchThread(id: summary.id, turns: [fresh], pending: Array(summary.questions.dropFirst())),
                       at: 0)
        currentThread = summary.id
        query = summary.questions.last ?? first
        start(fresh)
    }

    /// The search before (step 1) or after (-1) the one on screen, in the column's order.
    func openAdjacent(_ step: Int) {
        guard let at = threads.firstIndex(where: { $0.id == currentThread }) ?? (step > 0 ? -1 : nil) else { return }
        let next = at + step
        if threads.indices.contains(next) { open(threads[next].id) }
    }

    func forget(_ id: String) {
        threads.removeAll { $0.id == id }
        if currentThread == id { currentThread = nil }
        request("search_thread_forget", ["id": id]) { [weak self] _ in self?.loadPastThreads() }
    }
}
