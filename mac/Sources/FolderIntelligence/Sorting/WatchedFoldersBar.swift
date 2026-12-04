import SwiftUI

/// The folders watched for new files (Downloads, a scanner's folder…): add one, take one off.
struct WatchedFoldersBar: View {
    @ObservedObject var store: SortingStore

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(String(localized: "Watched folders"))
                .font(.system(size: 11.5, weight: .semibold))
                .foregroundStyle(Palette.muted)
            FlowRow(spacing: 6) {
                ForEach(store.watched, id: \.self) { folder in
                    HStack(spacing: 5) {
                        Image(systemName: "eye").font(.system(size: 10))
                        Text(FileManager.default.displayName(atPath: folder.path)).font(.system(size: 12))
                        Button { store.unwatch(folder) } label: {
                            Image(systemName: "xmark").font(.system(size: 9, weight: .semibold))
                        }
                        .buttonStyle(.plain)
                        .help(String(localized: "Stop watching \(folder.lastPathComponent)"))
                        .accessibilityLabel(Text(String(localized: "Stop watching \(folder.lastPathComponent)")))
                    }
                    .foregroundStyle(Palette.ink)
                    .padding(.horizontal, 9)
                    .padding(.vertical, 4)
                    .background(Palette.chip, in: Capsule())
                    .help(folder.path)
                }
                Button(String(localized: "Watch a Folder…"), action: store.chooseWatchedFolder)
                    .buttonStyle(TintLink())
                    .font(.system(size: 12))
            }
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 12)
    }
}
