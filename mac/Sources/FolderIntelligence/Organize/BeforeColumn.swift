import SwiftUI

/// How the folder is now: its folders (with how many files) and the loose files.
struct BeforeColumn: View {
    let proposal: OrganizeProposal

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(String(localized: "Now")).font(.system(size: 14, weight: .semibold)).foregroundStyle(Palette.ink)
            Text(String(localized: "\(proposal.files) files")).font(.system(size: 11.5, design: .monospaced))
                .foregroundStyle(Palette.muted)
            ScrollView {
                VStack(alignment: .leading, spacing: 6) {
                    ForEach(proposal.before, id: \.self) { row in
                        HStack(spacing: 8) {
                            Image(systemName: row.folder ? "folder" : "doc.on.doc")
                                .foregroundStyle(Palette.muted)
                                .frame(width: 18)
                            Text(row.folder ? row.name : String(localized: "Loose files"))
                                .font(.system(size: 13)).foregroundStyle(Palette.ink).lineLimit(1)
                            Spacer()
                            Text("\(row.files)").font(.system(size: 11.5, design: .monospaced)).foregroundStyle(Palette.muted)
                        }
                    }
                }
            }
        }
        .padding(20)
    }
}
