import SwiftUI

/// A folder as the Finder names it ("Documenti › Clienti › Rossi"): the last three steps from your
/// home, the full path on hover.
struct FolderTrail: View {
    let url: URL
    var emphasized = false

    var body: some View {
        HStack(spacing: 5) {
            Image(systemName: "folder")
                .font(.system(size: emphasized ? 13 : 11.5))
                .foregroundStyle(Palette.muted)
            Text(Self.steps(of: url).joined(separator: " › "))
                .font(.system(size: emphasized ? 14 : 13, weight: emphasized ? .semibold : .regular))
                .foregroundStyle(Palette.ink)
                .lineLimit(1)
                .truncationMode(.head)
        }
        .help(url.path)
    }

    static func steps(of url: URL, last: Int = 3) -> [String] {
        let home = FileManager.default.homeDirectoryForCurrentUser.standardizedFileURL.pathComponents
        var parts = url.standardizedFileURL.pathComponents
        let inHome = parts.starts(with: home)
        var names: [String] = []
        var path = URL(fileURLWithPath: "/")
        for (index, part) in parts.enumerated() where index > 0 {
            path.appendPathComponent(part)
            if inHome && index < home.count { continue }
            // the Finder's name ("Documenti" for Documents); a folder that does not exist yet keeps its own
            names.append(FileManager.default.fileExists(atPath: path.path)
                         ? FileManager.default.displayName(atPath: path.path) : part)
        }
        parts = names
        return parts.count > last ? ["…"] + parts.suffix(last) : (parts.isEmpty ? ["~"] : parts)
    }
}
