import SwiftUI

/// How it would be: the destination folders as a tree (subfolders inside their folder, new ones
/// marked), each file with where it comes from, and how many stay put. Untick what should stay.
struct AfterColumn: View {
    @ObservedObject var store: OrganizeStore
    let proposal: OrganizeProposal

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(proposal.method == "ai" ? String(localized: "After (AI proposal)") : String(localized: "After"))
                .font(.system(size: 14, weight: .semibold)).foregroundStyle(Palette.ink)
            Text(proposal.moves == 0 ? String(localized: "Already tidy: nothing to move.")
                                     : String(localized: "Untick the files that should stay where they are."))
                .font(.system(size: 12)).foregroundStyle(Palette.muted)
            ScrollView {
                VStack(alignment: .leading, spacing: 4) {
                    DestinationTreeContent(store: store, proposal: proposal, node: proposal.afterTree, depth: 0)
                    if proposal.staying > 0 {
                        Label(String(localized: "\(proposal.staying) files stay where they are, with their subfolders"),
                              systemImage: "pin")
                            .font(.system(size: 12)).foregroundStyle(Palette.muted)
                            .padding(.top, 8)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.trailing, 8)
            }
        }
        .padding(20)
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}
