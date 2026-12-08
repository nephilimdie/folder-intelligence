import SwiftUI

/// On the right of the search page: the searches of this session (working ones show their progress,
/// in the background) and the earlier ones the engine remembers; click one to go back to it.
struct SearchesPanel: View {
    @ObservedObject var store: SearchStore

    private var earlier: [ThreadSummary] {
        store.pastThreads.filter { past in !store.threads.contains { $0.id == past.id } }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text(String(localized: "Searches")).font(.system(size: 13, weight: .semibold))
                Spacer()
                Button(action: store.newSearch) { Image(systemName: "plus") }
                    .buttonStyle(.plain)
                    .foregroundStyle(.tint)
                    .help(String(localized: "New search"))
                    .accessibilityLabel(Text(String(localized: "New search")))
            }
            .padding(.horizontal, 14)
            .padding(.top, 16)
            .padding(.bottom, 8)
            ScrollView {
                VStack(alignment: .leading, spacing: 2) {
                    ForEach(store.threads) { thread in
                        row(title: thread.title, detail: detail(thread), working: thread.isWorking,
                            selected: thread.id == store.currentThread) { store.open(thread.id) }
                            .contextMenu { Button(String(localized: "Forget This Search")) { store.forget(thread.id) } }
                    }
                    if !earlier.isEmpty {
                        Text(String(localized: "Earlier"))
                            .font(.system(size: 11.5, weight: .semibold))
                            .foregroundStyle(Palette.muted)
                            .padding(.horizontal, 14)
                            .padding(.top, 14)
                            .padding(.bottom, 4)
                        ForEach(earlier) { past in
                            row(title: past.title, detail: detail(past), working: false, selected: false) {
                                store.resume(past)
                            }
                            .contextMenu { Button(String(localized: "Forget This Search")) { store.forget(past.id) } }
                        }
                    }
                    if store.threads.isEmpty && earlier.isEmpty {
                        Text(String(localized: "Your searches will gather here; they keep working while you start another one."))
                            .font(.system(size: 12))
                            .foregroundStyle(Palette.muted)
                            .padding(14)
                    }
                }
                .padding(.horizontal, 6)
            }
        }
        .frame(width: 260)
        .frame(maxHeight: .infinity, alignment: .top)
        .background(Palette.paper)
        .overlay(alignment: .leading) { Rectangle().fill(Palette.hairline).frame(width: 1) }
        .onAppear(perform: store.loadPastThreads)
    }

    private func row(title: String, detail: String, working: Bool, selected: Bool,
                     action: @escaping () -> Void) -> some View {
        Button(action: action) {
            HStack(alignment: .top, spacing: 8) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(title).font(.system(size: 13, weight: selected ? .semibold : .regular))
                        .foregroundStyle(Palette.ink).lineLimit(2)
                    Text(detail).font(.system(size: 11.5)).foregroundStyle(Palette.muted).lineLimit(1)
                }
                Spacer(minLength: 4)
                if working { ProgressView().controlSize(.mini) }
            }
            .padding(.horizontal, 8)
            .padding(.vertical, 7)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(selected ? Palette.lifted : .clear, in: RoundedRectangle(cornerRadius: 8, style: .continuous))
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
    }

    private func detail(_ thread: SearchThread) -> String {
        if thread.isWorking { return String(localized: "Working…") }
        let refinements = thread.turns.count - 1
        let files = thread.total.map { String(localized: "\($0) files") }
        let refined = refinements == 1 ? String(localized: "1 refinement")
            : refinements > 1 ? String(localized: "\(refinements) refinements") : nil
        return [files, refined].compactMap { $0 }.joined(separator: " · ")
    }

    private func detail(_ past: ThreadSummary) -> String {
        let when = past.date?.formatted(date: .abbreviated, time: .omitted) ?? ""
        let files = past.total.map { String(localized: "\($0) files") }
        return [when, files].compactMap { $0 }.filter { !$0.isEmpty }.joined(separator: " · ")
    }
}
