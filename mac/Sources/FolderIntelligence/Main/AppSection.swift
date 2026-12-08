import SwiftUI

/// The places in the window, in the sidebar's order: each with its symbol and its tile colour.
enum AppSection: String, CaseIterable, Identifiable {
    case search, photos, people, contacts, sorting, organize, talks, history

    var id: String { rawValue }

    var title: String {
        switch self {
        case .search: String(localized: "Search")
        case .photos: String(localized: "Photos")
        case .people: String(localized: "People")
        case .contacts: String(localized: "Contacts")
        case .sorting: String(localized: "Put Away")
        case .organize: String(localized: "Tidy Up")
        case .talks: String(localized: "Conversations")
        case .history: String(localized: "History")
        }
    }

    var symbol: String {
        switch self {
        case .search: "magnifyingglass"
        case .photos: "photo.on.rectangle.angled"
        case .people: "person.crop.circle"
        case .contacts: "person.crop.rectangle.stack"
        case .sorting: "tray.and.arrow.down.fill"
        case .organize: "folder.fill.badge.gearshape"
        case .talks: "bubble.left.and.bubble.right.fill"
        case .history: "clock.arrow.circlepath"
        }
    }

    var tint: Color {
        switch self {
        case .search: Color(red: 0.23, green: 0.51, blue: 0.96)
        case .photos: Color(red: 0.98, green: 0.45, blue: 0.09)
        case .people: Color(red: 0.93, green: 0.28, blue: 0.60)
        case .contacts: Color(red: 0.80, green: 0.56, blue: 0.16)
        case .sorting: Color(red: 0.06, green: 0.66, blue: 0.47)
        case .organize: Color(red: 0.55, green: 0.36, blue: 0.96)
        case .talks: Color(red: 0.05, green: 0.58, blue: 0.62)
        case .history: Color(red: 0.39, green: 0.45, blue: 0.55)
        }
    }

    /// What the page is for, under its title.
    var subtitle: String {
        switch self {
        case .search: String(localized: "Ask in your own words or type a name: the answer and the files, from everywhere on the Mac.")
        case .photos: String(localized: "Find a photo from another photo, or from a piece of it.")
        case .people: String(localized: "The faces in your photos: give them a name, then search by person.")
        case .contacts: String(localized: "Your Mac's contacts: merge doubles, tidy names and numbers, add photos from faces. Every change can be undone.")
        case .sorting: String(localized: "New files get a proposal of where to put them; nothing moves until you choose.")
        case .organize: String(localized: "See how a folder would be tidied, talk it over with the AI, then move.")
        case .talks: String(localized: "Every conversation about tidying a folder, with its proposals.")
        case .history: String(localized: "Every change made to your files and contacts, with Undo.")
        }
    }
}
