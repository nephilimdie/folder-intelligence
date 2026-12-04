import Foundation

/// One search and the questions that refined it ("only the 2022 ones", "the most recent"): the engine
/// keeps a session per thread, so a follow-up refines this search and not another one.
struct SearchThread: Identifiable {
    let id: String
    var turns: [Turn]
    /// Questions still to replay when an earlier search is resumed (asked one after the other).
    var pending: [String] = []

    var title: String { turns.first?.question ?? "" }
    var last: Turn? { turns.last }
    var isWorking: Bool { turns.contains { !$0.done } || !pending.isEmpty }

    /// The files to show: those of the latest question that found some.
    var hits: [FileHit] { turns.last(where: { !$0.hits.isEmpty })?.hits ?? [] }
    var table: FileTable? { turns.last(where: { !$0.hits.isEmpty })?.job?.results?.table }
    var total: Int? { turns.last(where: { $0.job?.results != nil })?.job?.results?.total }
}
