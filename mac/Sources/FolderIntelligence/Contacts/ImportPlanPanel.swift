import SwiftUI

/// What importing a contacts file would do, before it does it: who is added, who is completed.
struct ImportPlanPanel: View {
    let file: URL
    let steps: [ImportStepItem]
    let busy: Bool
    let apply: () -> Void
    let cancel: () -> Void

    private var added: [ImportStepItem] { steps.filter(\.isNew) }
    private var completed: [ImportStepItem] { steps.filter { !$0.isNew } }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            ContactsHeading(title: String(localized: "Import “\(file.lastPathComponent)”"), note: summary) {
                HStack(spacing: 8) {
                    Button(String(localized: "Cancel"), action: cancel)
                    Button(String(localized: "Import"), action: apply)
                        .buttonStyle(.borderedProminent)
                        .disabled(busy || steps.isEmpty)
                }
                .controlSize(.small)
            }
            if !completed.isEmpty {
                group(String(localized: "Completed with new numbers or emails"), completed) { step in
                    HStack(spacing: 8) {
                        BookCardLine(card: step.target ?? step.result)
                            .frame(maxWidth: .infinity, alignment: .leading)
                        Image(systemName: "arrow.right").font(.system(size: 10)).foregroundStyle(Palette.muted)
                        BookCardLine(card: step.result, emphasized: true)
                            .frame(maxWidth: .infinity, alignment: .leading)
                    }
                }
            }
            if !added.isEmpty {
                group(String(localized: "New contacts"), added) { BookCardLine(card: $0.card) }
            }
        }
        .padding(16)
        .background(Palette.lifted, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
        .overlay { RoundedRectangle(cornerRadius: 12, style: .continuous).strokeBorder(Palette.liftedEdge.opacity(0.4)) }
    }

    private var summary: String {
        steps.isEmpty
            ? String(localized: "Everyone in this file is already on the Mac with the same numbers and emails.")
            : String(localized: "\(added.count) new, \(completed.count) completed. Nobody is added twice; names already on the Mac stay as they are.")
    }

    private func group(_ title: String, _ items: [ImportStepItem],
                       @ViewBuilder row: @escaping (ImportStepItem) -> some View) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(title).font(.system(size: 12, weight: .semibold)).foregroundStyle(Palette.muted)
            ForEach(items.prefix(40)) { row($0) }
            if items.count > 40 {
                Text(String(localized: "and \(items.count - 40) more"))
                    .font(.system(size: 12)).foregroundStyle(Palette.muted)
            }
        }
    }
}
