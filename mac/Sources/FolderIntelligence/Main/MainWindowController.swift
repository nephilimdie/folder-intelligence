import AppKit
import SwiftUI

/// The one window of the app (a SwiftUI `Window` scene): every section lives there; the menu, the
/// Dock, the quick panel and notifications open it at the right page.
final class MainWindowController {
    let navigator = Navigator()
    let search: SearchStore
    let photos: PhotosStore
    let sorting: SortingStore
    let organize: OrganizeStore
    private let quickLook = QuickLookCoordinator()

    init(search: SearchStore, photos: PhotosStore, sorting: SortingStore, organize: OrganizeStore) {
        self.search = search
        self.photos = photos
        self.sorting = sorting
        self.organize = organize
    }

    private var window: NSWindow? {
        NSApp.windows.first { $0.identifier?.rawValue.hasPrefix(WindowOpener.mainID) == true }
    }

    var isVisible: Bool { window.map { $0.isVisible && $0.isKeyWindow } ?? false }

    func shows(_ section: AppSection) -> Bool { (window?.isVisible ?? false) && navigator.section == section }

    func show(_ section: AppSection? = nil) {
        if let section { navigator.section = section }
        NSApp.activate(ignoringOtherApps: true)
        if let window {
            window.makeKeyAndOrderFront(nil)
        } else {
            WindowOpener.shared.open()
        }
    }

    func newSearch() {
        show(.search)
        search.newSearch()
        focusSearch()
    }

    /// The search page with the cursor in its field (the start field, or "refine").
    func focusSearch() {
        show(.search)
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { self.search.requestFocus() }
    }

    func preview(_ files: [FileHit], index: Int) {
        guard files.indices.contains(index) else { return }
        quickLook.toggle(urls: files.map(\.url), index: index)
    }

    /// The window's content, for the scene.
    func view() -> MainView {
        MainView(navigator: navigator, search: search, photos: photos, sorting: sorting, organize: organize,
                 preview: { [weak self] files, index in self?.preview(files, index: index) })
    }
}
