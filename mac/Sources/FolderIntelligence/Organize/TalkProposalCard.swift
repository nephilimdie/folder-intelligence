import SwiftUI

/// A proposal in a past conversation: how many files, the folders, whether it was applied, and
/// "Reopen" to see it again (before and after) and move what still needs moving.
struct TalkProposalCard: View {
    let proposal: Talk.Proposal
    let previewed: URL?
    let select: (URL) -> Void
    let reopen: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 8) {
                Image(systemName: proposal.applied != nil ? "checkmark.circle" : "doc.text.magnifyingglass")
                    .foregroundStyle(Palette.muted)
                Text(String(localized: "Proposal: \(proposal.moves) files to move"))
                    .font(.system(size: 12.5, weight: .semibold)).foregroundStyle(Palette.ink)
                Text(proposal.applied != nil ? String(localized: "applied") : String(localized: "not applied"))
                    .font(.system(size: 11.5)).foregroundStyle(Palette.muted)
                Spacer()
                Button(String(localized: "Reopen"), action: reopen)
                    .disabled(proposal.moves == 0)
            }
            if !proposal.folders.isEmpty {
                Text(proposal.folders.map(\.name).joined(separator: " · "))
                    .font(.system(size: 12)).foregroundStyle(Palette.muted).lineLimit(3)
            }
            if let files = proposal.files, !files.isEmpty {
                DisclosureGroup(String(localized: "The files (\(proposal.moves))")) {
                    VStack(alignment: .leading, spacing: 0) {
                        ForEach(files) { pair in
                            // still where it was, or already moved
                            let here = FileManager.default.fileExists(atPath: pair.src) ? pair.src : pair.dst
                            let url = URL(fileURLWithPath: here)
                            PathRow(url: url, detail: "→ " + FolderTrail.steps(of: URL(fileURLWithPath: pair.dst)
                                .deletingLastPathComponent()).joined(separator: " › "),
                                    selected: previewed == url) { select(url) }
                        }
                    }
                }
                .font(.system(size: 12.5))
            }
        }
        .padding(12)
        .background(Palette.lifted, in: RoundedRectangle(cornerRadius: 10, style: .continuous))
        .overlay { RoundedRectangle(cornerRadius: 10, style: .continuous).strokeBorder(Palette.liftedEdge) }
        .padding(.leading, 0)
        .padding(.trailing, 80)
    }
}
