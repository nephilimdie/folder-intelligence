import Foundation

/// The Contacts page shows one of these at a time: every contact, or one kind of work.
enum ContactsTab: String, CaseIterable, Identifiable {
    case all, duplicates, fixes, photos

    var id: String { rawValue }

    func title(_ count: Int) -> String {
        switch self {
        case .all: String(localized: "All (\(count))")
        case .duplicates: String(localized: "Doubles (\(count))")
        case .fixes: String(localized: "To fix (\(count))")
        case .photos: String(localized: "Photos (\(count))")
        }
    }

    func count(in scan: BookScan) -> Int {
        switch self {
        case .all: scan.total
        case .duplicates: scan.duplicates.count
        case .fixes: scan.fixes.count
        case .photos: scan.photos.count
        }
    }
}
