import SwiftUI

/// Search in the window: the answer is a document. The question is the title, the AI's lines are
/// prose with the facts highlighted, the best three files are large preview cards, the others a quiet
/// list; choosing a file opens its preview on the right. The ask field floats at the bottom.
struct SearchPage: View {
    @ObservedObject var store: SearchStore
    let preview: ([FileHit], Int) -> Void
    let findPhoto: (FileHit) -> Void
    @State private var draft = ""
    @State private var chosen: FileHit?

    private let tint = AppSection.search.tint
    private var hits: [FileHit] { store.turn?.hits ?? [] }

    var body: some View {
        HStack(spacing: 0) {
            ZStack(alignment: .bottom) {
                if let turn = store.turn {
                    ScrollView { page(turn).padding(.bottom, 96) }
                    AskField(text: $draft, prompt: String(localized: "Ask something else…"), submit: send)
                        .frame(maxWidth: 640)
                        .padding(.horizontal, 28)
                        .padding(.top, 36)
                        .padding(.bottom, 20)
                        .frame(maxWidth: .infinity)
                        .background(LinearGradient(colors: [Palette.paper.opacity(0), Palette.paper, Palette.paper],
                                                   startPoint: .top, endPoint: .bottom))
                } else {
                    start
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            if let chosen {
                PreviewPane(url: chosen.url) { self.chosen = nil }
                    .transition(.move(edge: .trailing))
            }
        }
        .background(Palette.paper)
        .tint(tint)
        .animation(.easeOut(duration: 0.2), value: chosen?.id)
        .onChange(of: store.turn?.id) { chosen = nil }
    }

    /// An empty page: one big field and a few examples of what you can ask.
    private var start: some View {
        VStack(spacing: 22) {
            SectionTile(section: .search, size: 52)
            Text(String(localized: "What are you looking for?"))
                .font(.system(size: 34, weight: .bold))
                .foregroundStyle(Palette.ink)
            AskField(text: $draft, prompt: String(localized: "Ask in your own words, or type a file name"), large: true,
                     submit: send)
                .frame(maxWidth: 620)
            HStack(spacing: 8) {
                ForEach(Self.examples, id: \.self) { example in
                    Button(example) { draft = example; send() }
                        .buttonStyle(.bordered)
                        .controlSize(.regular)
                }
            }
        }
        .padding(40)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    private static var examples: [String] {
        [String(localized: "my most recent CV"), String(localized: "the invoices from March"),
         String(localized: "photos from last summer")]
    }

    private func page(_ turn: Turn) -> some View {
        VStack(alignment: .leading, spacing: 18) {
            Text(turn.question)
                .font(.system(size: 34, weight: .bold))
                .foregroundStyle(Palette.ink)
                .textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)
            if let text = turn.text, !text.isEmpty {
                if turn.error != nil {
                    Label(text, systemImage: "exclamationmark.triangle").font(.system(size: 15)).foregroundStyle(Palette.ink)
                } else {
                    AnswerProse(text: summary(turn, text), tint: tint)
                }
            }
            if !turn.done {
                HStack(spacing: 12) {
                    WorkProgress(progress: turn.progress).frame(maxWidth: 520)
                    Button(String(localized: "Stop")) { store.cancel() }.controlSize(.small)
                }
            }
            if let question = turn.confirmation { ConfirmBar(question: question, answer: store.answer) }
            if !hits.isEmpty { files }
        }
        .frame(maxWidth: 860, alignment: .leading)
        .padding(.horizontal, 36)
        .padding(.top, 28)
        .frame(maxWidth: .infinity)
    }

    private var files: some View {
        VStack(alignment: .leading, spacing: 18) {
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 16), count: 3), alignment: .leading,
                      spacing: 16) {
                ForEach(Array(hits.prefix(3).enumerated()), id: \.element.id) { index, hit in
                    FileCard(hit: hit, about: store.turn?.job?.results?.table?.row(hit.path)?.about,
                             selected: chosen == hit, select: { chosen = hit }, open: { FileActions.open(hit) },
                             preview: { preview(hits, index) }, findPhoto: findPhoto)
                }
            }
            if let table = store.turn?.job?.results?.table, !table.rows.isEmpty {
                VStack(alignment: .leading, spacing: 6) {
                    Text(String(localized: "All the files"))
                        .font(.system(size: 13, weight: .semibold))
                        .foregroundStyle(Palette.muted)
                    FileTableView(table: table, hits: hits, chosen: chosen, select: { chosen = $0 },
                                  preview: { preview(hits, $0) }, findPhoto: findPhoto)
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

    /// A list of files found says more than "N files": where most of them are and the newest one.
    private func summary(_ turn: Turn, _ text: String) -> String {
        guard turn.job?.results != nil, turn.job?.results?.summary == nil || hits.count > 0,
              text.count < 80, !hits.isEmpty else { return text }
        let total = turn.job?.results?.total ?? hits.count
        let places = Dictionary(grouping: hits, by: \.shortFolder).max { $0.value.count < $1.value.count }
        var lines = [String(localized: "\(total) files for “\(turn.question)”.")]
        if let place = places, place.value.count > 1 {
            lines.append(String(localized: "\(place.value.count) of them are in \(place.key)."))
        }
        if let newest = hits.compactMap(\.when).max() {
            lines.append(String(localized: "The newest is from \(newest.formatted(date: .long, time: .omitted))."))
        }
        return lines.joined(separator: " ")
    }

    private func send() {
        let text = draft.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }
        store.ask(text)
        draft = ""
    }
}
