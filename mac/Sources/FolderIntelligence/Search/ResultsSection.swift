import SwiftUI

/// The files of a search: the best three as large preview cards (each with a line about it), then
/// all of them in the table that suits them (or a plain list when the engine sent no table).
struct ResultsSection: View {
    let hits: [FileHit]
    let table: FileTable?
    @Binding var chosen: FileHit?
    let preview: ([FileHit], Int) -> Void
    let findPhoto: (FileHit) -> Void
    var excludeFolder: ((FileHit) -> Void)?

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 16), count: 3), alignment: .leading,
                      spacing: 16) {
                ForEach(Array(hits.prefix(3).enumerated()), id: \.element.id) { index, hit in
                    FileCard(hit: hit, about: table?.row(hit.path)?.about, selected: chosen == hit,
                             select: { chosen = hit }, open: { FileActions.open(hit) },
                             preview: { preview(hits, index) }, findPhoto: findPhoto, excludeFolder: excludeFolder)
                }
            }
            if let table, !table.rows.isEmpty {
                VStack(alignment: .leading, spacing: 6) {
                    Text(String(localized: "All the files"))
                        .font(.system(size: 13, weight: .semibold))
                        .foregroundStyle(Palette.muted)
                    FileTableView(table: table, hits: hits, chosen: chosen, select: { chosen = $0 },
                                  preview: { preview(hits, $0) }, findPhoto: findPhoto, excludeFolder: excludeFolder)
                }
            } else if hits.count > 3 {
                VStack(alignment: .leading, spacing: 2) {
                    Text(String(localized: "The others"))
                        .font(.system(size: 13, weight: .semibold))
                        .foregroundStyle(Palette.muted)
                        .padding(.bottom, 4)
                    ForEach(Array(hits.enumerated().dropFirst(3)), id: \.element.id) { index, hit in
                        FileListRow(hit: hit, selected: chosen == hit, select: { chosen = hit },
                                    open: { FileActions.open(hit) }, preview: { preview(hits, index) },
                                    findPhoto: findPhoto)
                    }
                }
            }
        }
    }
}
