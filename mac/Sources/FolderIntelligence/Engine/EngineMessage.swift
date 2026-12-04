import Foundation

/// The engine's short technical errors, said as a person would: what happened and what to do.
/// Anything not listed (already a sentence from the engine) passes through unchanged.
enum EngineMessage {
    static func human(_ raw: String) -> String {
        switch raw {
        case "file not found", "image not found":
            String(localized: "The file is no longer there: it may have been moved or deleted. Search for it again.")
        case "folder not found":
            String(localized: "That folder is no longer there. Choose it again.")
        case "folder not valid":
            String(localized: "You can't move files into that folder. Choose another one.")
        case "the file is already there":
            String(localized: "The file is already in that folder.")
        case "empty request":
            String(localized: "Write something to search for.")
        case "nothing to confirm", "plan expired: show the proposal again":
            String(localized: "This proposal is no longer current. Ask for it again to see it up to date.")
        case "operation not found", "proposal not found":
            String(localized: "That change is no longer in the history.")
        case "unknown group or empty name", "who is it?":
            String(localized: "Write a name for this face.")
        case "not a face of this person":
            String(localized: "That face no longer belongs to this person. Reload the page.")
        case "folder and a few words about it are needed":
            String(localized: "Choose a folder and tell the AI a few words about it.")
        default:
            raw
        }
    }
}
