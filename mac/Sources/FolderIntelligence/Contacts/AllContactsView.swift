import AppKit
import SwiftUI

/// Every contact of the Mac, in name order, with a search over names, numbers, emails and companies.
/// Double-click opens the contact in Contacts.
struct AllContactsView: View {
    let cards: [BookCard]
    @State private var query = ""

    private var shown: [BookCard] {
        let text = query.trimmingCharacters(in: .whitespaces)
        let digits = text.filter(\.isNumber)
        let found = text.isEmpty ? cards : cards.filter { card in
            card.name.localizedCaseInsensitiveContains(text) || card.org.localizedCaseInsensitiveContains(text)
                || card.emails.contains { $0.localizedCaseInsensitiveContains(text) }
                || (digits.count >= 3 && card.phones.contains { $0.filter(\.isNumber).contains(digits) })
        }
        return found.sorted { a, b in   // nameless contacts last
            if a.name.isEmpty != b.name.isEmpty { return !a.name.isEmpty }
            return a.shownName.localizedStandardCompare(b.shownName) == .orderedAscending
        }
    }

    var body: some View {
        let list = shown
        VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 12) {
                TextField(String(localized: "Search name, number or email"), text: $query)
                    .textFieldStyle(.roundedBorder)
                    .frame(maxWidth: 360)
                Text(query.isEmpty ? String(localized: "\(list.count) contacts") : String(localized: "\(list.count) found"))
                    .font(.system(size: 12)).monospacedDigit().foregroundStyle(Palette.muted)
                Spacer()
            }
            List(list) { card in
                BookCardLine(card: card)
                    .contentShape(Rectangle())
                    .onTapGesture(count: 2) { open(card) }
                    .contextMenu { Button(String(localized: "Open in Contacts")) { open(card) } }
            }
            .listStyle(.inset)
            .overlay {
                if list.isEmpty && !query.isEmpty {
                    ContentUnavailableView.search(text: query)
                }
            }
        }
        .padding(.horizontal, 24)
        .padding(.top, 16)
        .frame(maxWidth: 868)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    private func open(_ card: BookCard) {
        if let url = URL(string: "addressbook://\(card.id)") { NSWorkspace.shared.open(url) }
    }
}
