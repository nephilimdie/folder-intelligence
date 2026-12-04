import SwiftUI

/// One file on the tray: its print, where it came from, and the proposal. The best folder is the
/// lifted print with "Move Here"; the others sit below; nothing moves until you choose.
struct ArrivalCard: View {
    let arrival: Arrival
    @ObservedObject var store: SortingStore

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            header
            switch arrival.state {
            case .waiting:
                note(String(localized: "Waiting for its turn…"))
            case .thinking:
                WorkProgress(progress: arrival.progress)
            case .moving:
                HStack(spacing: 8) { ProgressView().controlSize(.small); note(String(localized: "Moving…")) }
            case .ready:
                proposal
            case .moved(let destination, let operation):
                moved(destination, undoable: operation != nil)
            case .failed(let message):
                note(message)
                Button(String(localized: "Choose a Folder…")) { store.chooseFolder(for: arrival) }
            }
        }
        .padding(14)
        .background(Palette.paper)
        .overlay(alignment: .bottom) { Rectangle().fill(Palette.hairline).frame(height: 1) }
    }

    private var header: some View {
        HStack(alignment: .center, spacing: 12) {
            Button { store.previewed = arrival.current } label: {
                HStack(spacing: 12) {
                    ThumbnailView(url: arrival.current, size: CGSize(width: 88, height: 88))
                        .frame(width: 44, height: 44)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(arrival.url.lastPathComponent)
                            .font(.system(size: 13.5, weight: .medium))
                            .foregroundStyle(Palette.ink)
                            .lineLimit(1)
                            .truncationMode(.middle)
                        Text(origin)
                            .font(.system(size: 12))
                            .foregroundStyle(Palette.muted)
                            .lineLimit(1)
                    }
                }
                .padding(4)
                .background(store.previewed == arrival.current ? Palette.lifted : .clear,
                            in: RoundedRectangle(cornerRadius: 8, style: .continuous))
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .help(String(localized: "Preview"))
            .onDrag { NSItemProvider(contentsOf: arrival.current) ?? NSItemProvider() }
            Spacer(minLength: 8)
            if !arrival.isDone {
                Button { store.dismiss(arrival) } label: {
                    Image(systemName: "xmark").font(.system(size: 11, weight: .semibold))
                }
                .buttonStyle(.plain)
                .foregroundStyle(Palette.muted)
                .help(String(localized: "Leave it where it is"))
                .accessibilityLabel(Text(String(localized: "Leave it where it is")))
            }
        }
    }

    private var origin: String {
        let folder = FileManager.default.displayName(atPath: arrival.url.deletingLastPathComponent().path)
        return arrival.watchedFolder != nil ? String(localized: "Arrived in \(folder)")
                                            : String(localized: "In \(folder)")
    }

    @ViewBuilder private var proposal: some View {
        if let best = arrival.choices.first {
            VStack(alignment: .leading, spacing: 6) {
                HStack(alignment: .center, spacing: 10) {
                    FolderTrail(url: best.url, emphasized: true)
                    if best.new { NewFolderTag() }
                    Spacer(minLength: 8)
                    Button(String(localized: "Move Here")) { store.move(arrival, to: best.url) }
                        .buttonStyle(.borderedProminent)
                }
                if !best.reason.isEmpty {
                    Text(best.reason)
                        .font(.system(size: 12.5))
                        .foregroundStyle(Palette.muted)
                        .fixedSize(horizontal: false, vertical: true)
                }
                if best.sameName {
                    Label(String(localized: "A file with this name is already there: this one will be kept as a copy with a number."),
                          systemImage: "doc.on.doc")
                        .font(.system(size: 12))
                        .foregroundStyle(Palette.muted)
                }
            }
            .padding(12)
            .background(Palette.lifted, in: RoundedRectangle(cornerRadius: 10, style: .continuous))
            .overlay { RoundedRectangle(cornerRadius: 10, style: .continuous).strokeBorder(Palette.liftedEdge) }
            .shadow(color: .black.opacity(0.06), radius: 3, x: 0, y: 1)
            VStack(alignment: .leading, spacing: 0) {
                ForEach(arrival.choices.dropFirst()) { choice in
                    ChoiceRow(choice: choice) { store.move(arrival, to: choice.url) }
                }
            }
        } else {
            note(String(localized: "No folder with similar files yet."))
        }
        Button(String(localized: "Another Folder…")) { store.chooseFolder(for: arrival) }
            .buttonStyle(TintLink())
            .font(.system(size: 12.5))
    }

    private func moved(_ destination: URL, undoable: Bool) -> some View {
        HStack(spacing: 8) {
            Image(systemName: "checkmark").font(.system(size: 11, weight: .semibold)).foregroundStyle(Palette.ink)
            Text(String(localized: "Moved to"))
                .font(.system(size: 12.5))
                .foregroundStyle(Palette.muted)
            FolderTrail(url: destination.deletingLastPathComponent())
            Spacer(minLength: 8)
            Button(String(localized: "Show")) { NSWorkspace.shared.activateFileViewerSelecting([destination]) }
            if undoable { Button(String(localized: "Undo")) { store.undo(arrival) } }
        }
        .buttonStyle(TintLink())
        .font(.system(size: 12.5))
    }

    private func note(_ text: String) -> some View {
        Text(text)
            .font(.system(size: 12.5))
            .foregroundStyle(Palette.muted)
            .fixedSize(horizontal: false, vertical: true)
    }
}
