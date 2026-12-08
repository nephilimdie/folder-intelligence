import AppKit
import SwiftUI

/// The untidy contacts of one kind: each as it is → as it becomes, one at a time or all together.
struct FixKindSection: View {
    let kind: FixKind
    let fixes: [CardFixItem]
    let busy: Bool
    let apply: ([CardFixItem]) -> Void

    @State private var confirmAll = false
    @State private var expanded = false
    private let shown = 8

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            ContactsHeading(title: "\(kind.title) (\(fixes.count))", note: kind.note) {
                Button(kind.actionTitle(fixes.count)) { confirmAll = true }
                    .controlSize(.small)
                    .disabled(busy)
            }
            VStack(spacing: 0) {
                ForEach(Array((expanded ? fixes : Array(fixes.prefix(shown))).enumerated()), id: \.element.rowID) { index, fix in
                    if index > 0 { Divider() }
                    row(fix)
                }
            }
            .background(Palette.card, in: RoundedRectangle(cornerRadius: 10, style: .continuous))
            .overlay { RoundedRectangle(cornerRadius: 10, style: .continuous).strokeBorder(Palette.cardEdge) }
            if fixes.count > shown {
                Button(expanded ? String(localized: "Show fewer") : String(localized: "Show all \(fixes.count)")) {
                    expanded.toggle()
                }
                .buttonStyle(.borderless)
                .font(.system(size: 12))
            }
        }
        .confirmationDialog(kind.deletes ? String(localized: "Delete \(fixes.count) contacts?")
                                         : String(localized: "Fix \(fixes.count) contacts?"),
                            isPresented: $confirmAll) {
            Button(kind.deletes ? String(localized: "Delete") : String(localized: "Fix"),
                   role: kind.deletes ? .destructive : nil) { apply(fixes) }
            Button(String(localized: "Cancel"), role: .cancel) {}
        } message: {
            Text(String(localized: "A copy is kept first: you can undo from History."))
        }
    }

    private func row(_ fix: CardFixItem) -> some View {
        HStack(spacing: 10) {
            BookCardLine(card: fix.before)
                .frame(maxWidth: .infinity, alignment: .leading)
            if let after = fix.after {
                Image(systemName: "arrow.right").font(.system(size: 10)).foregroundStyle(Palette.muted)
                BookCardLine(card: after, emphasized: true)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            if kind == .noName {
                Button(String(localized: "Open in Contacts")) { open(fix.before) }
                    .buttonStyle(.borderless)
            }
            Button(kind.deletes ? String(localized: "Delete") : String(localized: "Fix")) { apply([fix]) }
                .disabled(busy)
        }
        .controlSize(.small)
        .padding(.horizontal, 12)
        .padding(.vertical, 7)
    }

    private func open(_ card: BookCard) {
        if let url = URL(string: "addressbook://\(card.id)") { NSWorkspace.shared.open(url) }
    }
}
