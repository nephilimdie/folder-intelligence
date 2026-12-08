import AppKit
import SwiftUI
import UniformTypeIdentifiers

/// The full copies of the address book: what putting one back would change, then Restore (undoable
/// from History), or save it as a .vcf that Contacts opens even without this app.
struct BackupsSheet: View {
    @ObservedObject var store: AddressBookStore
    @Environment(\.dismiss) private var dismiss
    @State private var chosen: BackupItem?
    @State private var confirm = false

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(String(localized: "Backups")).font(.system(size: 17, weight: .semibold))
            Text(String(localized: "A full encrypted copy is kept every day you open Contacts or change something, for 30 days. Each change also keeps a copy of the contacts it touches, undoable from History."))
                .font(.system(size: 12)).foregroundStyle(Palette.muted)
                .fixedSize(horizontal: false, vertical: true)
            HStack(alignment: .top, spacing: 16) {
                List(store.backups, selection: $chosen) { backup in
                    VStack(alignment: .leading, spacing: 2) {
                        Text(backup.day).font(.system(size: 13))
                        Text(String(localized: "\(backup.contacts) contacts · \(ByteCountFormatter.string(fromByteCount: Int64(backup.size), countStyle: .file))"))
                            .font(.system(size: 11.5)).foregroundStyle(Palette.muted)
                    }
                    .tag(backup)
                }
                .frame(width: 240)
                detail.frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            }
            HStack {
                Button(String(localized: "Save Today's Address Book as .vcf…"), action: exportNow)
                Spacer()
                Button(String(localized: "Done")) { dismiss() }.keyboardShortcut(.defaultAction)
            }
        }
        .padding(20)
        .frame(width: 760, height: 520)
        .onAppear(perform: store.loadBackups)
        .onChange(of: chosen) { _, backup in if let backup { store.planRestore(backup) } }
        .confirmationDialog(String(localized: "Put the contacts back as they were?"), isPresented: $confirm, presenting: chosen) { backup in
            Button(String(localized: "Restore")) { store.restore(backup); dismiss() }
            Button(String(localized: "Cancel"), role: .cancel) {}
        } message: { _ in
            Text(String(localized: "Nobody is deleted. You can undo the restore from History."))
        }
    }

    @ViewBuilder private var detail: some View {
        if let backup = chosen {
            VStack(alignment: .leading, spacing: 10) {
                if let plan = store.restorePlan?.plan, store.restorePlan?.backup == backup.name {
                    Text(summary(plan)).font(.system(size: 12.5)).foregroundStyle(Palette.ink)
                        .fixedSize(horizontal: false, vertical: true)
                    List {
                        if !plan.back.isEmpty {
                            Section(String(localized: "Come back (deleted since)")) {
                                ForEach(plan.back) { BookCardLine(card: $0) }
                            }
                        }
                        if !plan.changed.isEmpty {
                            Section(String(localized: "Go back as they were")) {
                                ForEach(plan.changed) { change in
                                    HStack(spacing: 8) {
                                        BookCardLine(card: change.before).frame(maxWidth: .infinity, alignment: .leading)
                                        Image(systemName: "arrow.right").font(.system(size: 10)).foregroundStyle(Palette.muted)
                                        BookCardLine(card: change.after, emphasized: true).frame(maxWidth: .infinity, alignment: .leading)
                                    }
                                }
                            }
                        }
                    }
                    HStack {
                        Button(String(localized: "Save as .vcf…")) { export(backup) }
                        Spacer()
                        Button(String(localized: "Restore…")) { confirm = true }
                            .buttonStyle(.borderedProminent)
                            .disabled(plan.isEmpty || store.working)
                    }
                } else {
                    ProgressView().frame(maxWidth: .infinity, maxHeight: .infinity)
                }
            }
        } else {
            Text(String(localized: "Choose a copy to see what has changed since."))
                .foregroundStyle(Palette.muted)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
    }

    private func summary(_ plan: RestorePlanItem) -> String {
        plan.isEmpty
            ? String(localized: "Nothing has changed since this copy.")
            : String(localized: "Since this copy \(plan.back.count) contacts were deleted and \(plan.changed.count) changed. Restoring brings them back; the \(plan.addedSince) added later stay.")
    }

    private func export(_ backup: BackupItem) {
        let panel = NSSavePanel()
        panel.allowedContentTypes = [.vCard]
        panel.nameFieldStringValue = String(localized: "Contacts") + " " + backup.date + ".vcf"
        if panel.runModal() == .OK, let url = panel.url { store.exportBackup(backup, to: url) }
    }

    private func exportNow() {
        let panel = NSSavePanel()
        panel.allowedContentTypes = [.vCard]
        panel.nameFieldStringValue = String(localized: "Contacts") + ".vcf"
        if panel.runModal() == .OK, let url = panel.url { store.export(to: url) }
    }
}
