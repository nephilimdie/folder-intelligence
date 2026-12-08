import SwiftUI

/// Someone named in People whose contact has no photo: their face, ready to become it.
struct ContactPhotoRow: View {
    let proposal: ContactPhotoProposal
    let photos: PhotosStore
    let busy: Bool
    let use: () -> Void

    var body: some View {
        VStack(spacing: 8) {
            PortraitView(store: photos, person: proposal.person, size: 72)
            Text(proposal.name)
                .font(.system(size: 13, weight: .semibold))
                .foregroundStyle(Palette.ink)
                .lineLimit(1)
            Button(String(localized: "Use as photo"), action: use)
                .controlSize(.small)
                .disabled(busy)
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 6)
    }
}
