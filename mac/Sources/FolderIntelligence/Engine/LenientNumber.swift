import Foundation

/// A number the engine may send as a number or as text ("84,20"): never breaks the file it belongs to.
struct LenientNumber: Decodable, Equatable {
    let value: Double?

    init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        if let number = try? container.decode(Double.self) {
            value = number
        } else if let text = try? container.decode(String.self) {
            value = Double(text.replacingOccurrences(of: ",", with: ".").filter { "0123456789.-".contains($0) })
        } else {
            value = nil
        }
    }
}
