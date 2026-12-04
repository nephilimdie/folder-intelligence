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
    lazy var sorting = SortingWindowController(store: SortingStore(engine: store))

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
        store.openSorting = { [weak self] in
            self?.panel.hide()
            self?.sorting.show()
        }
        services.onPutAway = { [weak self] urls in self?.sorting.show(adding: urls) }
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
        notifier.onArrival = { [weak self] id, move in
            if move { self?.sorting.store.moveToFirstChoice(id) } else { self?.sorting.show() }
        }
        notifier.setup()
        watchArrivals()
        store.onJobFinished = { [weak self] job, seconds in
            guard let self, job.placement == nil, !self.panel.isVisible, seconds >= Notifier.minimumSeconds
            else { return }
            self.notifier.post(title: job.title, body: job.summaryLine)
        }

        store.start()
        showOnFirstLaunch()
    }

    /// New files in watched folders: a notification with the proposal (unless the tray is open), and
    /// the Dock badge counts the files waiting for you.
    private func watchArrivals() {
        let tray = sorting.store
        tray.onProposal = { [weak self] arrival in
            guard let self, !self.sorting.isVisible, let first = arrival.choices.first else { return }
            self.notifier.post(title: arrival.url.lastPathComponent,
                               body: String(localized: "Put it in \(first.display)? \(first.reason)"), arrival: arrival.id)
        }
        tray.$arrivals
            .map { arrivals in arrivals.filter { $0.state == .ready }.count }
            .removeDuplicates()
            .sink { count in NSApp.dockTile.badgeLabel = count > 0 ? "\(count)" : nil }
            .store(in: &subscriptions)
    }

    /// Files dropped on the Dock icon (or opened with the app): onto the tray.
    func application(_ application: NSApplication, open urls: [URL]) {
        sorting.show(adding: urls.filter(\.isFileURL))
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
        menu.addItem(withTitle: String(localized: "Put Files Away…"), action: #selector(dockSorting), keyEquivalent: "")
        menu.addItem(withTitle: String(localized: "Tidy Up Folders…"), action: #selector(dockOrganize), keyEquivalent: "")
        menu.items.forEach { $0.target = self }
        return menu
    }

    @objc private func dockSearch() { panel.show() }
    @objc private func dockPhoto() { photos.show(.search) }
    @objc private func dockPeople() { photos.show(.people) }
    @objc private func dockOrganize() { organize.show(.organize) }
    @objc private func dockSorting() { sorting.show() }

    func applicationWillTerminate(_ notification: Notification) {
        store.stop()   // the engine saves the encrypted index before it exits
    }
}
