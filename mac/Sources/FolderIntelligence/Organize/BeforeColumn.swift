import SwiftUI

/// How the folder is now: its folders and subfolders (open them to see the files) and the loose files.
struct BeforeColumn: View {
    @ObservedObject var store: OrganizeStore
    let proposal: OrganizeProposal

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(String(localized: "Now")).font(.system(size: 14, weight: .semibold)).foregroundStyle(Palette.ink)
            Text(String(localized: "\(proposal.beforeTree.count) files")).font(.system(size: 11.5, design: .monospaced))
                .foregroundStyle(Palette.muted)
            ScrollView {
                VStack(alignment: .leading, spacing: 4) {
                    FolderTreeContent(store: store, root: URL(fileURLWithPath: proposal.root, isDirectory: true),
                                      node: proposal.beforeTree, depth: 0)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.trailing, 8)
            }
        }
        .padding(20)
    }
}
