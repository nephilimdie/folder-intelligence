import SwiftUI

/// Search in the window. The search on screen reads as a document: the question as the title, the
/// AI's answer with the facts highlighted, your refinements and its replies, then the files as cards
/// and a table. The field at the bottom refines this search; on the right, every search you made,
/// working in the background, to go back to. Choosing a file opens its preview in that column.
struct SearchPage: View {
    @ObservedObject var store: SearchStore
    let preview: ([FileHit], Int) -> Void
    let findPhoto: (FileHit) -> Void
    @State private var draft = ""
    @State private var chosen: FileHit?

    var body: some View {
        HStack(spacing: 0) {
            ZStack(alignment: .bottom) {
                if let thread = store.thread {
                    ScrollViewReader { proxy in
                        ScrollView {
                            ThreadView(thread: thread, store: store, chosen: $chosen, preview: preview,
                                       findPhoto: findPhoto)
                                .padding(.bottom, 110)
                            Color.clear.frame(height: 1).id("end")
                        }
                        .onChange(of: thread.turns.count) { withAnimation { proxy.scrollTo("end") } }
                    }
                    refineField
                } else {
                    start
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            if let chosen {
                PreviewPane(url: chosen.url) { self.chosen = nil }
                    .transition(.move(edge: .trailing))
            } else {
                SearchesPanel(store: store)
            }
        }
        .background(Palette.paper)
        .tint(AppSection.search.tint)
        .animation(.easeOut(duration: 0.2), value: chosen?.id)
        .onChange(of: store.currentThread) { chosen = nil }
    }

    /// Talk to the AI about this search: "only the 2022 ones", "the most recent", "which is the
    /// highest?". Each question refines the same search.
    private var refineField: some View {
        AskField(text: $draft, prompt: String(localized: "Refine this search, or ask about these files…"),
                 submit: refine)
            .frame(maxWidth: 640)
            .padding(.horizontal, 28)
            .padding(.top, 36)
            .padding(.bottom, 20)
            .frame(maxWidth: .infinity)
            .background(LinearGradient(colors: [Palette.paper.opacity(0), Palette.paper, Palette.paper],
                                       startPoint: .top, endPoint: .bottom))
    }

    /// An empty page: one big field and a few examples of what you can ask.
    private var start: some View {
        VStack(spacing: 22) {
            SectionTile(section: .search, size: 52)
            Text(String(localized: "What are you looking for?"))
                .font(.system(size: 34, weight: .bold))
                .foregroundStyle(Palette.ink)
            AskField(text: $draft, prompt: String(localized: "Ask in your own words, or type a file name"), large: true,
                     submit: newSearch)
                .frame(maxWidth: 620)
            HStack(spacing: 8) {
                ForEach(Self.examples, id: \.self) { example in
                    Button(example) { draft = example; newSearch() }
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

    private func newSearch() {
        let text = draft.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }
        store.ask(text)
        draft = ""
    }

    private func refine() {
        let text = draft.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }
        store.ask(text, refine: true)
        draft = ""
    }
}
