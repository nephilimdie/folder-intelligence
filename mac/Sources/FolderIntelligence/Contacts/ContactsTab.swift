import Foundation

/// The three kinds of work on the Contacts page, one shown at a time.
enum ContactsTab: String, CaseIterable, Identifiable {
    case duplicates, fixes, photos

    var id: String { rawValue }

    func title(_ count: Int) -> String {
        switch self {
        case .duplicates: String(localized: "Doubles (\(count))")
        case .fixes: String(localized: "To fix (\(count))")
        case .photos: String(localized: "Photos (\(count))")
        }
    }

    func count(in scan: BookScan) -> Int {
        switch self {
        case .duplicates: scan.duplicates.count
        case .fixes: scan.fixes.count
        case .photos: scan.photos.count
        }
    }
}
