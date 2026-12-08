import SwiftUI
import UniformTypeIdentifiers

/// The Mac's address book, tidied: doubles to merge, untidy contacts, photos from faces, a Google
/// export to bring in. Nothing changes until you click; every change is copied first and undoable.
struct ContactsPage: View {
    @ObservedObject var store: AddressBookStore
    let photos: PhotosStore

    @State private var confirmMergeAll = false
    /// The chosen kind lives with the page; `-FIContactsTab fixes` only picks the first one.
    @State private var tab = ContactsTab(rawValue: UserDefaults.standard.string(forKey: "FIContactsTab") ?? "")
        ?? .all
    @State private var shownGroups = 50
    @State private var showBackups = UserDefaults.standard.bool(forKey: "FIContactsBackups")
    private let faceColumns = [GridItem(.adaptive(minimum: 130, maximum: 160), spacing: 14)]

    var body: some View {
        SectionPage(section: .contacts) {
            HStack(spacing: 8) {
                Button(String(localized: "Import from Google…"), action: chooseImport)
                Button(String(localized: "Backups…")) { showBackups = true }
            }
            .disabled(store.scan?.available != true || store.working)
        } content: {
            content
        }
        .onAppear(perform: store.refresh)
        .overlay(alignment: .bottom) { lastChange }
        .sheet(isPresented: $showBackups) { BackupsSheet(store: store) }
    }

    @ViewBuilder private var content: some View {
        if let scan = store.scan, !scan.available {
            EmptyPage(title: String(localized: "Allow access to Contacts"), symbol: "person.crop.circle.badge.questionmark",
                      message: String(localized: "The app reads your contacts on this Mac to find doubles and untidy entries. Nothing changes until you choose."),
                      action: String(localized: "Allow Access"), perform: store.allowAccess)
        } else if let scan = store.scan {
            VStack(spacing: 0) {
                ContactsTabBar(tab: $tab, scan: scan)
                    .padding(.top, 14)
                if tab == .all {
                    AllContactsView(cards: scan.cards)
                } else {
                    ScrollView { list(scan).padding(24) }
                        .defaultScrollAnchor(.top)
                        .id(tab)   // each kind starts from the top
                }
            }
        } else {
            ProgressView().frame(maxWidth: .infinity, maxHeight: .infinity)
        }
    }

    private func list(_ scan: BookScan) -> some View {
        VStack(alignment: .leading, spacing: 28) {
            if let error = store.error {
                Label(error, systemImage: "exclamationmark.triangle.fill")
                    .font(.system(size: 12)).foregroundStyle(.orange)
            }
            if let file = store.importFile, let steps = store.importSteps {
                ImportPlanPanel(file: file, steps: steps, busy: store.working,
                                apply: store.applyImport, cancel: store.cancelImport)
            }
            if scan.toDo == 0 && store.importSteps == nil {
                allTidy(scan.total)
            }
            if scan.toDo > 0 {
                switch tab {
                case .all: EmptyView()
                case .duplicates: duplicates(scan.duplicates)
                case .fixes: fixes(scan.fixes)
                case .photos: faces(scan.photos)
                }
            }
            Text(String(localized: "Every day a full copy of the address book is kept, encrypted, for 30 days: see Backups."))
                .font(.system(size: 11.5)).foregroundStyle(Palette.faint)
        }
        .frame(maxWidth: 820, alignment: .leading)
        .frame(maxWidth: .infinity)
    }

    private func allTidy(_ total: Int) -> some View {
        ContentUnavailableView {
            Label(String(localized: "Your contacts are in order"), systemImage: "checkmark.circle")
        } description: {
            Text(String(localized: "No doubles and nothing to fix among \(total) contacts. To bring in your Google contacts, export them from Google Contacts as vCard and choose Import from Google."))
        }
    }

    @ViewBuilder private func duplicates(_ groups: [DuplicateGroupItem]) -> some View {
        if groups.isEmpty {
            nothing(String(localized: "No doubles."))
        } else {
            doubles(groups)
        }
    }

    private func doubles(_ groups: [DuplicateGroupItem]) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            ContactsHeading(title: String(localized: "Doubles"),
                            note: String(localized: "The same person saved more than once. Merging keeps every number and email.")) {
                Button(String(localized: "Merge All…")) { confirmMergeAll = true }
                    .controlSize(.small)
                    .disabled(store.working || groups.count < 2)
            }
            VStack(spacing: 10) {   // 50 at a time: a lazy stack would scroll the page on its own
                ForEach(groups.prefix(shownGroups)) { group in
                    DuplicateGroupCard(group: group, busy: store.working,
                                       merge: { store.merge([group]) }, ignore: { store.ignore(group) })
                }
            }
            if groups.count > shownGroups {
                Button(String(localized: "Show \(min(50, groups.count - shownGroups)) more")) { shownGroups += 50 }
                    .buttonStyle(.borderless)
                    .font(.system(size: 12))
            }
        }
        .confirmationDialog(String(localized: "Merge \(groups.count) groups of doubles?"), isPresented: $confirmMergeAll) {
            Button(String(localized: "Merge All")) { store.merge(groups) }
            Button(String(localized: "Cancel"), role: .cancel) {}
        } message: {
            Text(String(localized: "A copy is kept first: you can undo from History."))
        }
    }

    @ViewBuilder private func fixes(_ all: [CardFixItem]) -> some View {
        if all.isEmpty {
            nothing(String(localized: "No contacts to fix."))
        }
        ForEach(FixKind.allCases, id: \.self) { kind in
            let fixes = all.filter { $0.kind == kind.rawValue }
            if !fixes.isEmpty {
                FixKindSection(kind: kind, fixes: fixes, busy: store.working, apply: store.fix)
            }
        }
    }

    private func nothing(_ text: String) -> some View {
        Text(text).font(.system(size: 13)).foregroundStyle(Palette.muted)
    }

    @ViewBuilder private func faces(_ proposals: [ContactPhotoProposal]) -> some View {
        if proposals.isEmpty {
            nothing(String(localized: "No photos to propose: name people in People and link them to a contact."))
        } else {
            faceGrid(proposals)
        }
    }

    private func faceGrid(_ proposals: [ContactPhotoProposal]) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            ContactsHeading(title: String(localized: "Photos from faces"),
                            note: String(localized: "People named in People whose contact has no photo: their clearest face can become it.")) {
                EmptyView()
            }
            LazyVGrid(columns: faceColumns, spacing: 14) {
                ForEach(proposals) { proposal in
                    ContactPhotoRow(proposal: proposal, photos: photos, busy: store.working) { store.usePhoto(proposal) }
                }
            }
        }
    }

    @ViewBuilder private var lastChange: some View {
        if let last = store.lastChange {
            HStack(spacing: 12) {
                Text(last.text).font(.system(size: 13)).foregroundStyle(Palette.ink)
                Button(String(localized: "Undo"), action: store.undoLast).disabled(store.working)
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 10)
            .background(Palette.lifted, in: Capsule())
            .overlay { Capsule().strokeBorder(Palette.liftedEdge) }
            .shadow(color: .black.opacity(0.15), radius: 8, y: 3)
            .padding(.bottom, 18)
        }
    }

    private func chooseImport() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.vCard]
        panel.message = String(localized: "In Google Contacts choose Export, then vCard. Choose that file here.")
        if panel.runModal() == .OK, let url = panel.url { store.planImport(url) }
    }
}
