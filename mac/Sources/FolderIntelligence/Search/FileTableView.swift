import SwiftUI

/// The files found as a table that fits them: the name with a short line about the file, then the
/// columns the engine chose (type, issuer, date, amount…). Click a header to sort; click a row to
/// preview it, double click to open.
struct FileTableView: View {
    let table: FileTable
    let hits: [FileHit]
    let chosen: FileHit?
    let select: (FileHit) -> Void
    let preview: (Int) -> Void
    var findPhoto: ((FileHit) -> Void)?
    /// Leaves this file's folder out of the search (a refinement of the same search).
    var excludeFolder: ((FileHit) -> Void)?

    @State private var sortKey: String?
    @State private var ascending = false

    var body: some View {
        VStack(spacing: 0) {
            header
            Divider()
            ForEach(sorted, id: \.hit.id) { item in
                row(item.hit, index: item.index)
                Divider().opacity(0.5)
            }
            if !table.footer.isEmpty { footer }
        }
    }

    private var sorted: [(hit: FileHit, index: Int)] {
        let items = Array(hits.enumerated()).map { (hit: $0.element, index: $0.offset) }
        guard let sortKey else { return items }
        return items.sorted { a, b in
            let left = value(a.hit, sortKey), right = value(b.hit, sortKey)
            return ascending ? left < right : left > right
        }
    }

    private func value(_ hit: FileHit, _ key: String) -> String {
        guard let row = table.row(hit.path) else { return "" }
        if let number = row.sort[key] { return String(format: "%020.4f", number + 1e12) }
        return key == "name" ? hit.name.lowercased() : (row.cells[key] ?? "").lowercased()
    }

    // MARK: - Parts

    private var header: some View {
        HStack(spacing: 12) {
            headerButton(key: "name", label: String(localized: "Name"), numeric: false)
                .frame(maxWidth: .infinity, alignment: .leading)
            ForEach(table.columns) { column in
                headerButton(key: column.key, label: column.label, numeric: column.numeric)
                    .frame(width: Self.width(column.key), alignment: column.numeric ? .trailing : .leading)
            }
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 6)
    }

    private func headerButton(key: String, label: String, numeric: Bool) -> some View {
        Button {
            if sortKey == key { ascending.toggle() } else { sortKey = key; ascending = !numeric }
        } label: {
            HStack(spacing: 3) {
                Text(label)
                if sortKey == key {
                    Image(systemName: ascending ? "chevron.up" : "chevron.down").font(.system(size: 9, weight: .bold))
                }
            }
            .font(.system(size: 12, weight: .semibold))
            .foregroundStyle(sortKey == key ? Palette.ink : Palette.muted)
        }
        .buttonStyle(.plain)
        .help(String(localized: "Sort by \(label)"))
        .accessibilityValue(Text(sortKey == key ? (ascending ? String(localized: "ascending")
                                                              : String(localized: "descending")) : ""))
    }

    private func row(_ hit: FileHit, index: Int) -> some View {
        let row = table.row(hit.path)
        let selected = chosen == hit
        return HStack(alignment: .center, spacing: 12) {
            HStack(spacing: 12) {
                ThumbnailView(url: hit.url, size: CGSize(width: 64, height: 76))
                    .frame(width: 28, height: 34)
                VStack(alignment: .leading, spacing: 2) {
                    Text(hit.name)
                        .font(.system(size: 13.5, weight: .medium))
                        .foregroundStyle(Palette.ink)
                        .lineLimit(1)
                        .truncationMode(.middle)
                    if let about = row?.about, !about.isEmpty {
                        Text(about)
                            .font(.system(size: 12))
                            .foregroundStyle(Palette.muted)
                            .lineLimit(2)
                    }
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            ForEach(table.columns) { column in
                Text(row?.cells[column.key] ?? "")
                    .font(.system(size: 12.5, weight: column.key == "amount" ? .semibold : .regular))
                    .monospacedDigit()
                    .foregroundStyle(column.key == "amount" ? Palette.ink : Palette.muted)
                    .lineLimit(2)
                    .frame(width: Self.width(column.key), alignment: column.numeric ? .trailing : .leading)
            }
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 7)
        .background(selected ? Palette.lifted : .clear, in: RoundedRectangle(cornerRadius: 8, style: .continuous))
        .contentShape(Rectangle())
        .onTapGesture(count: 2) { FileActions.open(hit) }
        .onTapGesture { select(hit) }
        .onDrag { NSItemProvider(contentsOf: hit.url) ?? NSItemProvider() }
        .contextMenu {
            FileMenu(hit: hit, open: { FileActions.open(hit) }, preview: { preview(index) }, findPhoto: findPhoto)
            if let excludeFolder {
                Divider()
                Button(String(localized: "Leave Out the “\(hit.url.deletingLastPathComponent().lastPathComponent)” Folder")) {
                    excludeFolder(hit)
                }
            }
        }
        .help(hit.path)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }

    /// The total of the amounts, under their column (the last one).
    private var footer: some View {
        HStack {
            Spacer()
            ForEach(table.footer.sorted(by: { $0.key < $1.key }), id: \.key) { _, text in
                Text(text).font(.system(size: 13, weight: .bold)).monospacedDigit().foregroundStyle(Palette.ink)
            }
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 10)
    }

    /// Columns sized to what they hold: who issued it needs room, a date does not.
    static func width(_ key: String) -> CGFloat {
        switch key {
        case "issuer", "camera", "folder": 170
        case "kind": 110
        case "amount": 100
        case "date", "taken", "modified": 86
        default: 76
        }
    }
}
