import AppKit
import SwiftUI
import UniformTypeIdentifiers

/// Where the names suggested for faces come from: the Mac's Contacts and the imported files, with a
/// way to add the missing ones (a Google account on the Mac, or a .vcf export). Nothing is read or
/// imported until you click.
struct ContactSourcesView: View {
    @ObservedObject var book: ContactsBook
    /// Re-reads the suggestions after an import or a removal.
    let refresh: () -> Void
    @State private var result: String?

    private static let internetAccounts = URL(string: "x-apple.systempreferences:com.apple.Internet-Accounts-Settings.extension")!

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(String(localized: "Contacts")).font(.system(size: 15, weight: .semibold)).foregroundStyle(Palette.ink)
            Text(summary).font(.system(size: 12)).foregroundStyle(Palette.muted)
            ForEach(book.sources) { source in
                HStack(spacing: 8) {
                    Image(systemName: "person.crop.rectangle.stack").foregroundStyle(Palette.muted)
                    Text(String(localized: "\(source.count) names from \(source.label)"))
                        .font(.system(size: 12.5)).monospacedDigit().foregroundStyle(Palette.ink)
                    Button(String(localized: "Remove")) { book.forget(source); refresh() }
                        .buttonStyle(TintLink())
                        .font(.system(size: 12))
                }
            }
            Text(String(localized: "Missing your Google contacts? Add the Google account to this Mac with Contacts turned on: they arrive by themselves and stay up to date. Or export them from Google Contacts as vCard and import the file."))
                .font(.system(size: 12)).foregroundStyle(Palette.muted)
                .frame(maxWidth: 560, alignment: .leading)
            HStack(spacing: 12) {
                Button(String(localized: "Open Internet Accounts…")) { NSWorkspace.shared.open(Self.internetAccounts) }
                Button(String(localized: "Import Contacts File…"), action: choose)
                if let result {
                    Text(result).font(.system(size: 12)).foregroundStyle(Palette.muted)
                }
            }
        }
        .onAppear { book.loadImported() }
    }

    private var summary: String {
        if book.macDenied {
            return String(localized: "Access to the Mac's Contacts is off (System Settings › Privacy › Contacts).")
        }
        if book.macLoaded {
            return String(localized: "\(book.macCount) names from the Mac's Contacts, suggested while you name a face.")
        }
        return String(localized: "Names from the Mac's Contacts are suggested while you name a face.")
    }

    private func choose() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.vCard]
        panel.allowsMultipleSelection = false
        panel.prompt = String(localized: "Import")
        guard panel.runModal() == .OK, let url = panel.url else { return }
        result = String(localized: "Importing…")
        book.importFile(url) { found in
            result = found.map { String(localized: "\($0) names imported.") }
                ?? String(localized: "This file has no contacts that can be read.")
            refresh()
        }
    }
}
