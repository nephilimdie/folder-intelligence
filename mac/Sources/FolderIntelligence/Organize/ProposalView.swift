import SwiftUI

/// Choose a folder and a way to tidy it; see how it is now and how it would be; leave out what
/// should stay; then move. Nothing moves before "Move", and every move can be undone.
struct ProposalView: View {
    @ObservedObject var store: OrganizeStore
    @State private var confirming = false

    var body: some View {
        VStack(spacing: 0) {
            if store.folder != nil { options }
            if store.folder != nil {
                AIConversation(store: store)
            }
            if store.working {
                ProgressView().frame(maxWidth: .infinity, maxHeight: .infinity)
            } else if let proposal = store.proposal {
                HStack(alignment: .top, spacing: 0) {
                    BeforeColumn(store: store, proposal: proposal)
                        .frame(width: store.previewed == nil ? 300 : 260)
                        .overlay(alignment: .trailing) { Rectangle().fill(Palette.hairline).frame(width: 1) }
                    AfterColumn(store: store, proposal: proposal)
                    if let url = store.previewed {
                        PreviewPane(url: url) { store.previewed = nil }
                    }
                }
                applyBar(proposal)
            } else {
                ContentUnavailableView {
                    Label(String(localized: "Choose a folder to tidy up"), systemImage: "folder.badge.gearshape")
                } description: {
                    Text(String(localized: "You will see how it would be tidied before anything moves."))
                } actions: {
                    Button(String(localized: "Choose folder…"), action: choose)
                        .buttonStyle(.borderedProminent)
                        .controlSize(.large)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
        }
        .onDrop(of: [.fileURL], isTargeted: nil) { providers in
            _ = providers.first?.loadObject(ofClass: URL.self) { url, _ in
                guard let url, url.hasDirectoryPath else { return }
                DispatchQueue.main.async { store.choose(url) }
            }
            return true
        }
    }

    private var options: some View {
        HStack(spacing: 14) {
            Button(String(localized: "Choose folder…"), action: choose)
            if let folder = store.folder {
                Label(folder.path.replacingOccurrences(of: NSHomeDirectory(), with: "~"), systemImage: "folder")
                    .font(.system(size: 12.5))
                    .foregroundStyle(Palette.ink)
                    .lineLimit(1)
                    .truncationMode(.head)
            }
            Spacer()
            Picker(String(localized: "Tidy by"), selection: $store.method) {
                Text(String(localized: "Type")).tag(OrganizeStore.Method.type)
                Text(String(localized: "Year")).tag(OrganizeStore.Method.year)
                Text(String(localized: "Year and month")).tag(OrganizeStore.Method.yearMonth)
            }
            .pickerStyle(.segmented)
            .frame(width: 300)
            Toggle(String(localized: "Subfolders too"), isOn: $store.recursive)
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 12)
        .onChange(of: store.method) { store.propose() }
        .onChange(of: store.recursive) { store.propose() }
    }

    private func applyBar(_ proposal: OrganizeProposal) -> some View {
        HStack(spacing: 12) {
            Text(String(localized: "\(store.toMove) files to move · \(store.excluded.count) left out"))
                .font(.system(size: 12.5)).monospacedDigit()
                .foregroundStyle(Palette.muted)
            Spacer()
            Button(String(localized: "Move \(store.toMove) files")) { confirming = true }
                .buttonStyle(.borderedProminent)
                .disabled(store.toMove == 0)
                .keyboardShortcut(.defaultAction)
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 12)
        .overlay(alignment: .top) { Rectangle().fill(Palette.hairline).frame(height: 1) }
        .confirmationDialog(String(localized: "Move \(store.toMove) files?"), isPresented: $confirming) {
            Button(String(localized: "Move")) { store.apply() }
            Button(String(localized: "Cancel"), role: .cancel) {}
        } message: {
            Text(String(localized: "Every move is recorded: you can undo it from History."))
        }
    }

    private func choose() {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.message = String(localized: "Choose the folder to tidy up")
        if panel.runModal() == .OK, let url = panel.url { store.choose(url) }
    }
}
