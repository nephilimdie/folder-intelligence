import Foundation

/// The local model as the engine last checked it: "ready", "off" (with the reason) or "none" (the
/// engine runs without AI by choice).
struct LocalAIStatus: Decodable, Equatable {
    let state: String
    let engine: String?
    let label: String?
    let model: String?
    let reason: String?

    var isOff: Bool { state == "off" }
}
