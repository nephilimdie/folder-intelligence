import SwiftUI

/// A folder of the "Now" tree: name and count; opened, its subfolders and its files.
struct FolderTreeRow: View {
    let node: FolderNode
    let depth: Int

    var body: some View {
        TreeDisclosure(depth: depth, expanded: false) {
            HStack(spacing: 8) {
                Image(systemName: "folder").foregroundStyle(Palette.muted)
                Text(node.name).font(.system(size: 13)).foregroundStyle(Palette.ink).lineLimit(1)
                Spacer(minLength: 8)
                Text("\(node.count)").font(.system(size: 11.5, design: .monospaced)).foregroundStyle(Palette.muted)
            }
        } content: {
            FolderTreeContent(node: node, depth: depth + 1)
        }
    }
}

/// What is inside a folder of the "Now" tree (also the top of the tree itself).
struct FolderTreeContent: View {
    let node: FolderNode
    let depth: Int

    var body: some View {
        ForEach(node.folders) { FolderTreeRow(node: $0, depth: depth) }
        ForEach(node.files, id: \.self) { name in
            HStack(spacing: 8) {
                Image(systemName: "doc").font(.system(size: 11)).foregroundStyle(Palette.muted)
                Text(name).font(.system(size: 12.5)).foregroundStyle(Palette.ink).lineLimit(1).truncationMode(.middle)
            }
            .padding(.leading, TreeIndent.file(depth - 1))
        }
        if node.more > 0 {
            Text(String(localized: "and \(node.more) more files"))
                .font(.system(size: 12)).foregroundStyle(Palette.muted)
                .padding(.leading, TreeIndent.file(depth - 1))
        }
    }
}
