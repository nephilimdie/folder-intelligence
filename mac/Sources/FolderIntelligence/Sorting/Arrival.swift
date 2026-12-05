import Foundation

/// One file waiting to be put away: dropped on the tray or arrived in a watched folder.
struct Arrival: Identifiable, Equatable {
    enum State: Equatable {
        case waiting                               // in line for a proposal
        case thinking(job: String?)
        case ready
        case moving
        case moved(to: URL, operation: String?)
        case failed(String)
    }

    let id = UUID()
    var url: URL
    /// The watched folder it arrived in (nil: you brought it).
    let watchedFolder: URL?
    var state: State = .waiting
    var choices: [PlaceChoice] = []
    var companions: [String] = []
    var progress: EngineJob.Progress?

    var isDone: Bool {
        if case .moved = state { return true }
        return false
    }

    /// Where the file is now: its new place once moved.
    var current: URL {
        if case .moved(let destination, _) = state { return destination }
        return url
    }

    var jobId: String? {
        if case .thinking(let job) = state { return job }
        return nil
    }
}
