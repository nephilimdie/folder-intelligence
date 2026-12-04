import SwiftUI

/// A proposal in a past conversation: how many files, the folders, whether it was applied, and
/// "Reopen" to see it again (before and after) and move what still needs moving.
struct TalkProposalCard: View {
    let proposal: Talk.Proposal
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
        }
        .padding(12)
        .background(Palette.lifted, in: RoundedRectangle(cornerRadius: 10, style: .continuous))
        .overlay { RoundedRectangle(cornerRadius: 10, style: .continuous).strokeBorder(Palette.liftedEdge) }
        .padding(.leading, 0)
        .padding(.trailing, 80)
    }
}
