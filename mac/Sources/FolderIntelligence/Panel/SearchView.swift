import SwiftUI
import UniformTypeIdentifiers

/// The contact sheet: the field, the film edge, the answer, the frames, the key hints.
struct SearchView: View {
    @ObservedObject var store: SearchStore
    let hide: () -> Void
    let quickLook: () -> Void
    let followSelection: () -> Void

    static let loupeWidth: CGFloat = 400
    static let loupeHeight: CGFloat = 360

    @FocusState private var focused: Bool
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    private var hintState: HintBar.State {
        if let question = store.confirmation {
            return .confirming(defaultsToNo: question.destructive == true)
        }
        if store.selection != nil { return .choosing(count: store.hits.count) }
        if !store.hits.isEmpty { return .files(count: store.hits.count) }
        return store.query.isEmpty ? .empty(canRecall: store.turn != nil) : .typing
    }
    @State private var dropTargeted = false

    var body: some View {
        VStack(spacing: 0) {
            field
            FilmEdge(store: store)
            if showsAnswer {
                AnswerView(store: store)
            }
            if !store.hits.isEmpty {
                HStack(alignment: .top, spacing: 0) {
                    FrameList(store: store, open: open, preview: quickLook, minHeight: Self.loupeHeight)
                    LoupePane(hit: store.selectedHit, open: open, findPhoto: { store.openPhotos(.search, $0.url) })
                        .frame(width: Self.loupeWidth,
                               height: FrameList.height(rows: store.hits.count, minHeight: Self.loupeHeight))
                }
            } else if store.query.isEmpty {
                SuggestionList(store: store)
            } else if !store.showsTurn && !store.searching && store.isReady {
                Text(String(localized: "No files for “\(store.query)” · ↵ asks the assistant"))
                    .font(.system(size: 13.5))
                    .foregroundStyle(Palette.muted)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.horizontal, 20)
                    .padding(.vertical, 16)
            }
            HintBar(state: hintState)
        }
        // one width while there are files (the preview column is always there): nothing jumps on ↓
        .frame(width: store.hits.isEmpty ? 728 : 728 + Self.loupeWidth)
        .animation(reduceMotion ? nil : .easeOut(duration: 0.18), value: store.hits.isEmpty)
        .background(Palette.paper)
        .clipShape(RoundedRectangle(cornerRadius: 18, style: .continuous))
        .overlay {   // the sheet's rim, and a faint light on its top edge so it reads on a dark desktop
            RoundedRectangle(cornerRadius: 18, style: .continuous)
                .strokeBorder(dropTargeted ? Palette.ink : Palette.rim, lineWidth: dropTargeted ? 2 : 1)
            RoundedRectangle(cornerRadius: 18, style: .continuous)
                .inset(by: 1)
                .strokeBorder(LinearGradient(colors: [.white.opacity(0.07), .clear], startPoint: .top,
                                             endPoint: .center), lineWidth: 1)
                .allowsHitTesting(false)
        }
        .shadow(color: .black.opacity(0.32), radius: 26, x: 0, y: 16)
        .padding(24)
        .frame(width: SearchPanelController.size.width, height: SearchPanelController.size.height,
               alignment: .top)
        .onDrop(of: [.fileURL], isTargeted: $dropTargeted, perform: dropped)
        .onAppear { focused = true }
        .onChange(of: store.focusRequest) { focused = true }
        .onChange(of: store.selection) { followSelection() }   // the open preview follows ↑ ↓
    }

    private var showsAnswer: Bool {
        store.showsTurn || store.notice != nil || !(store.isReady || store.status == .starting)
    }

    private var field: some View {
        HStack(spacing: 12) {
            Image(systemName: "magnifyingglass")
                .font(.system(size: 20, weight: .medium))
                .foregroundStyle(Palette.muted)
            TextField(String(localized: "Ask or search your files"), text: $store.query)
                .textFieldStyle(.plain)
                .font(.system(size: 24))
                .foregroundStyle(Palette.ink)
                .tint(Palette.mark)
                .focused($focused)
                .onKeyPress(.downArrow) { store.moveSelection(1); return .handled }
                .onKeyPress(.upArrow) { up() }
                .onKeyPress(.escape) { escape(); return .handled }
                .onKeyPress(.space) { store.selection == nil ? .ignored : look() }
                .onKeyPress(.return, phases: .down) { press in enter(press) }
                .onKeyPress(characters: .decimalDigits, phases: .down) { press in frameShortcut(press) }
                .onKeyPress(characters: CharacterSet(charactersIn: "yY"), phases: .down) { press in
                    press.modifiers.contains(.command) && store.selection != nil ? look() : .ignored
                }
            if !store.isAnswering {   // the other ways in: a photo, the people in your photos
                HStack(spacing: 14) {
                    Button { store.openPhotos(.search, nil) } label: {
                        Image(systemName: "photo.on.rectangle.angled").font(.system(size: 16))
                    }
                    .help(String(localized: "Search with a photo"))
                    .accessibilityLabel(Text(String(localized: "Search with a photo")))
                    Button { store.openPhotos(.people, nil) } label: {
                        Image(systemName: "person.2").font(.system(size: 16))
                    }
                    .help(String(localized: "People"))
                    .accessibilityLabel(Text(String(localized: "People")))
                    Button { store.openSorting() } label: {
                        Image(systemName: "tray.and.arrow.down").font(.system(size: 16))
                    }
                    .help(String(localized: "Put files away"))
                    .accessibilityLabel(Text(String(localized: "Put files away")))
                    Button { store.openOrganize(.organize) } label: {
                        Image(systemName: "folder.badge.gearshape").font(.system(size: 16))
                    }
                    .help(String(localized: "Tidy up folders"))
                    .accessibilityLabel(Text(String(localized: "Tidy up folders")))
                }
                .buttonStyle(.plain)
                .foregroundStyle(Palette.muted)
            }
            if store.isAnswering {
                Button { store.cancel() } label: {
                    Image(systemName: "stop.circle.fill").font(.system(size: 18))
                }
                .buttonStyle(.plain)
                .foregroundStyle(Palette.muted)
                .help(String(localized: "Stop"))
            }
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 16)
    }

    // MARK: - Keys

    private func enter(_ press: KeyPress) -> KeyPress.Result {
        if press.modifiers.contains(.command), let hit = store.selectedHit ?? store.hits.first {
            FileActions.reveal(hit)
            hide()
        } else if let hit = store.selectedHit {
            open(hit)
        } else if let question = store.confirmation {
            store.answer(question.destructive != true)   // a change to files defaults to No
        } else {
            store.ask()
        }
        return .handled
    }

    /// ↑ moves up the files; on an empty sheet it brings back the last question and its answer.
    private func up() -> KeyPress.Result {
        if store.hits.isEmpty && store.query.isEmpty, let last = store.turn?.question {
            store.query = last
        } else {
            store.moveSelection(-1)
        }
        return .handled
    }

    private func escape() {
        if store.selection != nil {
            store.selection = nil
        } else {
            hide()
        }
    }

    private func look() -> KeyPress.Result {
        quickLook()
        return .handled
    }

    /// ⌘1…⌘9 open that frame.
    private func frameShortcut(_ press: KeyPress) -> KeyPress.Result {
        guard press.modifiers.contains(.command), let number = Int(press.characters),
              number >= 1, number <= store.hits.count else { return .ignored }
        open(store.hits[number - 1])
        return .handled
    }

    private func open(_ hit: FileHit) {
        FileActions.open(hit)
        hide()
    }

    private func dropped(_ providers: [NSItemProvider]) -> Bool {
        guard let provider = providers.first else { return false }
        _ = provider.loadObject(ofClass: URL.self) { url, _ in
            guard let url else { return }
            DispatchQueue.main.async { store.handleDropped([url]) }
        }
        return true
    }
}
