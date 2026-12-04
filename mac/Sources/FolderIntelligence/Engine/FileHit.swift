import Foundation
import UniformTypeIdentifiers

/// A file found by the engine.
struct FileHit: Decodable, Identifiable, Equatable {
    let path: String
    let name: String
    let folder: String
    let title: String?
    let snippet: String?
    let description: String?
    let size: Int?
    let mtime: Double?
    let date: String?
    let amount: LenientNumber?   // an invoice's or a bill's total, when the engine read it
    let match: String?   // cercando con una foto: perché corrisponde ("ritaglio", "stessa foto"…)
    let faces: [[Double]]?   // foto di una persona: dove sta il suo volto (0…1, origine in alto a sinistra)

    /// The person's faces in this photo, as fractions of the photo.
    var faceRects: [CGRect] {
        (faces ?? []).compactMap { box in
            box.count == 4 ? CGRect(x: box[0], y: box[1], width: box[2], height: box[3]) : nil
        }
    }

    var id: String { path }
    var url: URL { URL(fileURLWithPath: path) }

    /// Where it is, as a person says it: the last two folders ("Casa › Utenze"); the full path is
    /// in the tooltip.
    var shortFolder: String {
        let home = NSHomeDirectory()
        let inside = folder.hasPrefix(home) ? String(folder.dropFirst(home.count)) : folder
        let parts = inside.split(separator: "/").map(String.init)
        return parts.isEmpty ? "~" : parts.suffix(2).joined(separator: " › ")
    }

    /// The document's own date when known (an invoice's date), otherwise when it was last changed.
    var when: Date? {
        if let date, date.count >= 10 {
            let parser = DateFormatter()
            parser.locale = Locale(identifier: "en_US_POSIX")
            parser.dateFormat = "yyyy-MM-dd"
            if let parsed = parser.date(from: String(date.prefix(10))) { return parsed }
        }
        return mtime.map { Date(timeIntervalSince1970: $0) }
    }

    /// One line that helps choosing: the engine's snippet or description, without line breaks.
    var hint: String? {
        let raw = [snippet, description].compactMap { $0 }.first { !$0.isEmpty }
        let words = raw?.split(whereSeparator: { $0.isWhitespace }) ?? []
        return words.isEmpty ? nil : words.joined(separator: " ")
    }

    /// The amount as money ("84,20 €").
    var amountText: String? {
        amount?.value.map { $0.formatted(.currency(code: "EUR")) }
    }

    var isImage: Bool {
        UTType(filenameExtension: url.pathExtension)?.conforms(to: .image) ?? false
    }
}
