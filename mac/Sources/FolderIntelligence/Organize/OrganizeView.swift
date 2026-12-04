import SwiftUI

/// Tidy up a folder (see first, then move) and the history of every change (with Undo).
struct OrganizeView: View {
    @ObservedObject var store: OrganizeStore

    var body: some View {
        VStack(spacing: 0) {
            Picker("", selection: $store.tab) {
                Text(String(localized: "Tidy up")).tag(OrganizeStore.Tab.organize)
                Text(String(localized: "Conversations")).tag(OrganizeStore.Tab.talks)
                Text(String(localized: "History")).tag(OrganizeStore.Tab.history)
            }
            .pickerStyle(.segmented)
            .labelsHidden()
            .frame(width: 420)
            .padding(.top, 14)
            .padding(.bottom, 12)
            FilmStrip()
            if let message = store.message {
                HStack(spacing: 10) {
                    Image(systemName: "checkmark.circle").foregroundStyle(Palette.muted)
                    Text(message).font(.system(size: 13)).foregroundStyle(Palette.ink)
                    if let id = store.lastOperation {
                        Button(String(localized: "Undo")) { store.undo(id) }
                    }
                    Spacer()
                }
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .overlay(alignment: .bottom) { Rectangle().fill(Palette.hairline).frame(height: 1) }
            }
            switch store.tab {
            case .organize: ProposalView(store: store)
            case .talks: TalksView(store: store)
            case .history: HistoryView(store: store)
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Palette.paper)
    }
}
