import Foundation

/// One question asked in the panel and what the engine answered.
struct Turn {
    let id = UUID()
    let question: String
    let startedAt = Date()
    var jobId: String?
    var job: EngineJob?
    var progress: EngineJob.Progress?
    var done = false
    var error: String?
    /// Asked while the local model was off: answered by plain word search.
    var withoutAI = false

    var hits: [FileHit] { job?.results?.items ?? [] }
    var text: String? { error ?? job?.text }
    var confirmation: EngineJob.Confirmation? { done && error == nil ? job?.needsConfirmation : nil }
}
