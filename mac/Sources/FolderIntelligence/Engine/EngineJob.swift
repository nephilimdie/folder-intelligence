import Foundation

/// One request running in the engine: progress while it works, then the answer, the files found
/// and, when an action needs it, a yes/no question.
struct EngineJob: Decodable, Identifiable {
    struct Progress: Decodable, Equatable {
        let phase: String?
        let done: Int?
        let total: Int?
        let fraction: Double?
        let message: String?
    }

    struct Confirmation: Decodable, Equatable {
        let question: String?
        let destructive: Bool?
        let yesLabel: String?
        let noLabel: String?
    }

    struct Results: Decodable {
        let total: Int
        let summary: String?
        let items: [FileHit]
        let table: FileTable?   // the columns that suit these files, a line about each, the total
    }

    let id: String
    let title: String
    let status: String
    let progress: Progress?
    let elapsedS: Double?
    let text: String?
    let results: Results?
    let needsConfirmation: Confirmation?
    let error: String?
    let proposal: OrganizeProposal?   // tidy up with AI: the proposal to look at
    let placement: FilePlacement?     // where to put a new file

    var isRunning: Bool { status == "running" }

    /// One line for a notification.
    var summaryLine: String {
        if let summary = results?.summary, !summary.isEmpty { return summary }
        let first = (text ?? "").split(separator: "\n").first.map(String.init) ?? ""
        return first.isEmpty ? String(localized: "Done.") : first
    }
}
