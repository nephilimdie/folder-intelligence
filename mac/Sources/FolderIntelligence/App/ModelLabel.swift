import Foundation

/// How a model reads in Settings: what it trades, and how much memory it takes while working.
enum ModelLabel {
    static func of(_ model: String) -> String {
        switch model {
        case "gemma4:e4b": return String(localized: "Recommended · Gemma 4 E4B · fast, about 9 GB")
        case "qwen3.5:4b": return String(localized: "Light · Qwen 3.5 4B · about 4 GB")
        case "qwen2.5:14b": return String(localized: "Accurate but slow · Qwen 2.5 14B · about 9 GB")
        default: return model
        }
    }
}
