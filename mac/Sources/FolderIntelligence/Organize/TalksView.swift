import SwiftUI

/// Every conversation about tidying a folder, newest first: what you asked, what the AI answered,
/// and each proposal (moved or not), which you can reopen to look at it again and apply it.
struct TalksView: View {
    @ObservedObject var store: OrganizeStore
    @State private var confirmDelete: TalkSummary?

    var body: some View {
        if store.talks.isEmpty {
            ContentUnavailableView {
                Label(String(localized: "No conversations yet."), systemImage: "bubble.left.and.bubble.right")
            } description: {
                Text(String(localized: "When you ask the AI how to tidy a folder, the conversation and its proposals are kept here."))
            } actions: {
                Button(String(localized: "Tidy Up a Folder…")) { store.engine.openOrganize(.organize) }
                    .buttonStyle(.borderedProminent)
            }
            .onAppear(perform: store.loadTalks)
        } else {
            list
        }
    }

    private var list: some View {
        HStack(spacing: 0) {
            List(store.talks, selection: $store.selectedTalk) { talk in
                VStack(alignment: .leading, spacing: 3) {
                    Text(talk.shortRoot).font(.system(size: 13, weight: .semibold)).lineLimit(1).truncationMode(.head)
                    Text(talk.first).font(.system(size: 12)).foregroundStyle(.secondary).lineLimit(2)
                    Text("\(talk.date?.formatted(date: .abbreviated, time: .shortened) ?? talk.updated) · "
                         + String(localized: "\(talk.proposals) proposals"))
                        .font(.system(size: 11)).monospacedDigit().foregroundStyle(.secondary)
                }
                .padding(.vertical, 3)
                .tag(talk.id)
                .contextMenu {
                    Button(String(localized: "Delete Conversation…"), role: .destructive) { confirmDelete = talk }
                }
            }
            .frame(width: 340)
            .scrollContentBackground(.hidden)
            .overlay {
                if store.talks.isEmpty {
                    Text(String(localized: "No conversations yet.")).foregroundStyle(Palette.muted)
                }
            }
            Rectangle().fill(Palette.hairline).frame(width: 1)
            detail
            if let url = store.previewed {
                PreviewPane(url: url) { store.previewed = nil }
            }
        }
        .onAppear(perform: store.loadTalks)
        .onChange(of: store.selectedTalk) { _, id in store.loadTalk(id) }
        .confirmationDialog(String(localized: "Delete this conversation?"), isPresented: Binding(
            get: { confirmDelete != nil }, set: { if !$0 { confirmDelete = nil } }), presenting: confirmDelete) { talk in
            Button(String(localized: "Delete"), role: .destructive) { store.deleteTalk(talk.id) }
            Button(String(localized: "Cancel"), role: .cancel) {}
        } message: { _ in
            Text(String(localized: "Only the conversation is deleted: files and changes already made stay as they are."))
        }
    }

    @ViewBuilder private var detail: some View {
        if let talk = store.talk {
            ScrollView {
                VStack(alignment: .leading, spacing: 10) {
                    Text(talk.root.replacingOccurrences(of: NSHomeDirectory(), with: "~"))
                        .font(.system(size: 14, weight: .semibold)).foregroundStyle(Palette.ink)
                    Text(String(localized: "Started \(TalkDate.shown(talk.started))"))
                        .font(.system(size: 11.5)).foregroundStyle(Palette.muted)
                    ForEach(Array(talk.messages.enumerated()), id: \.offset) { _, message in
                        TalkBubble(text: message.content, fromUser: message.fromUser)
                        if let proposal = talk.proposal(message.proposal) {
                            TalkProposalCard(proposal: proposal, previewed: store.previewed,
                                             select: { store.previewed = $0 }) { store.reopen(proposal.id) }
                        }
                    }
                }
                .padding(20)
                .frame(maxWidth: .infinity, alignment: .leading)
            }
        } else {
            Text(String(localized: "Choose a conversation to read it again and reopen its proposals."))
                .font(.system(size: 13)).foregroundStyle(Palette.muted)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
    }
}
