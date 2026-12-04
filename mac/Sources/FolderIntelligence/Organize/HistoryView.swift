import SwiftUI

/// Every change made to your files, newest first; choose one to see what moved and undo it.
struct HistoryView: View {
    @ObservedObject var store: OrganizeStore
    @State private var confirmUndo: HistoryOperation?

    var body: some View {
        if store.operations.isEmpty {
            ContentUnavailableView(String(localized: "No changes yet."), systemImage: "clock.arrow.circlepath",
                                   description: Text(String(localized: "Files you move, tidy up or put away appear here, each with Undo.")))
        } else {
            list
        }
    }

    private var list: some View {
        HStack(spacing: 0) {
            List(store.operations, selection: $store.selectedOperation) { op in
                VStack(alignment: .leading, spacing: 3) {
                    HStack {
                        Text(op.label).font(.system(size: 13, weight: .semibold))
                        Spacer()
                        Text(op.statusLabel).font(.system(size: 11)).foregroundStyle(.secondary)
                    }
                    Text(op.shortRoot).font(.system(size: 11.5)).foregroundStyle(.secondary).lineLimit(1)
                        .truncationMode(.head)
                    Text("\(op.date?.formatted(date: .abbreviated, time: .shortened) ?? op.ts) · "
                         + String(localized: "\(op.moved) files"))
                        .font(.system(size: 11)).monospacedDigit().foregroundStyle(.secondary)
                }
                .padding(.vertical, 3)
                .tag(op.id)
            }
            .frame(width: 340)
            .scrollContentBackground(.hidden)
            .overlay {
                if store.operations.isEmpty {
                    Text(String(localized: "No changes yet.")).foregroundStyle(Palette.muted)
                }
            }
            Rectangle().fill(Palette.hairline).frame(width: 1)
            detail
        }
        .onChange(of: store.selectedOperation) { _, id in store.loadMoves(id) }
        .confirmationDialog(String(localized: "Undo this change?"), isPresented: Binding(
            get: { confirmUndo != nil }, set: { if !$0 { confirmUndo = nil } }), presenting: confirmUndo) { op in
            Button(String(localized: "Put the files back")) { store.undo(op.id) }
            Button(String(localized: "Cancel"), role: .cancel) {}
        } message: { _ in
            Text(String(localized: "The files go back where they were. If something was changed since, you will be told."))
        }
    }

    @ViewBuilder
    private var detail: some View {
        if let op = store.operations.first(where: { $0.id == store.selectedOperation }) {
            VStack(alignment: .leading, spacing: 10) {
                HStack {
                    Text(op.label).font(.system(size: 15, weight: .semibold)).foregroundStyle(Palette.ink)
                    Spacer()
                    Button(String(localized: "Undo this change")) { confirmUndo = op }
                        .disabled(!op.undoable || store.working)
                }
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 6) {
                        ForEach(store.moves) { move in
                            VStack(alignment: .leading, spacing: 1) {
                                Text(URL(fileURLWithPath: move.dst).lastPathComponent)
                                    .font(.system(size: 12.5)).foregroundStyle(Palette.ink)
                                    .strikethrough(move.restored)
                                Text(short(move.src) + "  →  " + short(move.dst))
                                    .font(.system(size: 11)).foregroundStyle(Palette.muted).lineLimit(1).truncationMode(.middle)
                            }
                        }
                    }
                }
            }
            .padding(20)
            .frame(maxWidth: .infinity, alignment: .leading)
        } else {
            Text(String(localized: "Choose a change to see the files it moved."))
                .foregroundStyle(Palette.muted)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
    }

    private func short(_ path: String) -> String {
        URL(fileURLWithPath: path).deletingLastPathComponent().path.replacingOccurrences(of: NSHomeDirectory(), with: "~")
    }
}
