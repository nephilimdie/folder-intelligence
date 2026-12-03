import AppKit
import Combine
import UniformTypeIdentifiers

/// Wires the pieces together: engine (through the store), global shortcut, panel, Finder Services,
/// notifications.
final class AppDelegate: NSObject, NSApplicationDelegate {
    let store = SearchStore()
    let preferences = Preferences()
    lazy var panel = SearchPanelController(store: store)
    lazy var photos = PhotosWindowController(store: PhotosStore(engine: store))
    lazy var organize = OrganizeWindowController(store: OrganizeStore(engine: store))

    private let hotKey = HotKey()
    private let services = ServiceProvider()
    private let notifier = Notifier()
    private let dockProgress = DockProgress()
    private var subscriptions = Set<AnyCancellable>()

    func applicationDidFinishLaunching(_ notification: Notification) {
        signal(SIGPIPE, SIG_IGN)   // writing to an engine that just quit must not kill the app

        hotKey.action = { [weak self] in self?.panel.toggle() }
        preferences.$shortcut
            .sink { [weak self] shortcut in
                guard let self else { return }
                self.preferences.shortcutAvailable = self.hotKey.register(shortcut)
            }
            .store(in: &subscriptions)

        store.openPhotos = { [weak self] tab, image in
            self?.panel.hide()
            self?.photos.show(tab, image: image)
        }
        preferences.$showInDock
            .sink { show in NSApp.setActivationPolicy(show ? .regular : .accessory) }
            .store(in: &subscriptions)
        store.$background
            .map { $0?.fraction }
            .removeDuplicates { a, b in
                // a new bar only every whole percent: the Dock redraws a picture each time
                a.map { Int($0 * 100) } == b.map { Int($0 * 100) }
            }
            .sink { [weak self] fraction in self?.dockProgress.show(fraction) }
            .store(in: &subscriptions)
        store.openOrganize = { [weak self] tab in
            self?.panel.hide()
            self?.organize.show(tab)
        }
        services.onFiles = { [weak self] urls in
            guard let self, let first = urls.first else { return }
            if UTType(filenameExtension: first.pathExtension)?.conforms(to: .image) == true {
                self.photos.show(.search, image: first)
            } else {
                self.store.handleDropped(urls)
                self.panel.show()
            }
        }
        NSApp.servicesProvider = services
        NSUpdateDynamicServices()

        notifier.onOpen = { [weak self] in self?.panel.show() }
        notifier.setup()
        store.onJobFinished = { [weak self] job, seconds in
            guard let self, !self.panel.isVisible, seconds >= Notifier.minimumSeconds else { return }
            self.notifier.post(title: job.title, body: job.summaryLine)
        }

        store.start()
        showOnFirstLaunch()
    }

    /// The first time the app opens, the sheet appears so you see where it lives; afterwards only the
    /// shortcut or the menu bar open it. `-FIQuery "text"` (command line) opens it with a question;
    /// `-FIPhotos search|people [-FIPhotoImage path]` opens the Photos and people window.
    private func showOnFirstLaunch() {
        let defaults = UserDefaults.standard
        let query = defaults.string(forKey: "FIQuery")
        if let tab = defaults.string(forKey: "FIPhotos").flatMap(PhotosStore.Tab.init(rawValue:)) {
            let image = defaults.string(forKey: "FIPhotoImage").map { URL(fileURLWithPath: $0) }
            DispatchQueue.main.asyncAfter(deadline: .now() + 2) { self.photos.show(tab, image: image) }
            return
        }
        guard !defaults.bool(forKey: "launchedBefore") || query != nil else { return }
        defaults.set(true, forKey: "launchedBefore")
        panel.show()
        if let query { store.query = query }
    }

    /// Click on the Dock icon: the search, like the shortcut.
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        panel.show()
        return false
    }

    /// Right click on the Dock icon.
    func applicationDockMenu(_ sender: NSApplication) -> NSMenu? {
        let menu = NSMenu()
        menu.addItem(withTitle: String(localized: "Search Your Files…"), action: #selector(dockSearch), keyEquivalent: "")
        menu.addItem(withTitle: String(localized: "Search with a Photo…"), action: #selector(dockPhoto), keyEquivalent: "")
        menu.addItem(withTitle: String(localized: "People in Photos…"), action: #selector(dockPeople), keyEquivalent: "")
        menu.addItem(withTitle: String(localized: "Tidy Up Folders…"), action: #selector(dockOrganize), keyEquivalent: "")
        menu.items.forEach { $0.target = self }
        return menu
    }

    @objc private func dockSearch() { panel.show() }
    @objc private func dockPhoto() { photos.show(.search) }
    @objc private func dockPeople() { photos.show(.people) }
    @objc private func dockOrganize() { organize.show(.organize) }

    func applicationWillTerminate(_ notification: Notification) {
        store.stop()   // the engine saves the encrypted index before it exits
    }
}
