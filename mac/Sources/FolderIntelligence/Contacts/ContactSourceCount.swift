import Foundation

/// One imported file of contacts and how many names it brought, as the engine keeps them.
struct ContactSourceCount: Decodable, Identifiable, Equatable {
    let label: String
    let count: Int

    var id: String { label }
}
