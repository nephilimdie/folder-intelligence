import AppKit
import Combine
import UniformTypeIdentifiers

/// Wires the pieces together: engine (through the store), the window, the quick panel, the global
/// shortcut, Finder Services, notifications.
final class AppDelegate: NSObject, NSApplicationDelegate {
    let store = SearchStore()
    let preferences = Preferences()
    lazy var panel = SearchPanelController(store: store)
    lazy var main = MainWindowController(search: store, photos: PhotosStore(engine: store),
                                         sorting: SortingStore(engine: store), organize: OrganizeStore(engine: store))

    private let hotKey = HotKey()
    private let services = ServiceProvider()
    private let notifier = Notifier()
    private let dockProgress = DockProgress()
    private lazy var toast = ArrivalToastController(store: main.sorting)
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

        // every other part of the app is a page of the one window
        store.openPhotos = { [weak self] tab, image in
            guard let self else { return }
            self.panel.hide()
            if let image { self.main.photos.load(image) }
            self.main.show(tab == .people ? .people : .photos)
        }
        store.openOrganize = { [weak self] tab in
            self?.panel.hide()
            self?.main.show(tab == .history ? .history : (tab == .talks ? .talks : .organize))
        }
        store.openSorting = { [weak self] in
            self?.panel.hide()
            self?.main.show(.sorting)
        }
        store.openWindow = { [weak self] in
            self?.panel.hide()
            self?.main.show(.search)
        }

        services.onPutAway = { [weak self] urls in self?.putAway(urls) }
        services.onFiles = { [weak self] urls in
            guard let self, let first = urls.first else { return }
            if UTType(filenameExtension: first.pathExtension)?.conforms(to: .image) == true {
                self.store.openPhotos(.search, first)
            } else {
                self.store.handleDropped(urls)
                self.panel.show()
            }
        }
        NSApp.servicesProvider = services
        NSUpdateDynamicServices()

        notifier.onOpen = { [weak self] in self?.main.show(.search) }
        notifier.onArrival = { [weak self] id, move in
            if move { self?.main.sorting.moveToFirstChoice(id) } else { self?.main.show(.sorting) }
        }
        notifier.setup()
        watchArrivals()
        store.onJobFinished = { [weak self] job, seconds in
            guard let self, job.placement == nil, !self.panel.isVisible, !self.main.isVisible,
                  seconds >= Notifier.minimumSeconds else { return }
            self.notifier.post(title: job.title, body: job.summaryLine)
        }

        store.start()
        showOnLaunch()
    }

    /// New files in watched folders: a notification with the proposal (unless that page is open), and
    /// the Dock badge counts the files waiting for you.
    private func watchArrivals() {
        let tray = main.sorting
        // a pop-up with the proposal and its buttons (and the menu bar shows how many wait)
        toast.openPage = { [weak self] in
            self?.toast.hide()
            self?.main.show(.sorting)
        }
        tray.onProposal = { [weak self] arrival in
            guard let self, !(self.main.shows(.sorting) && NSApp.isActive), !arrival.choices.isEmpty else { return }
            self.toast.announce(arrival)
        }
        tray.$arrivals
            .map { arrivals in arrivals.filter { $0.state == .ready }.count }
            .removeDuplicates()
            .sink { count in NSApp.dockTile.badgeLabel = count > 0 ? "\(count)" : nil }
            .store(in: &subscriptions)
    }

    private func putAway(_ urls: [URL]) {
        let files = urls.filter { $0.isFileURL && FileManager.default.fileExists(atPath: $0.path) }
        guard !files.isEmpty else { return }   // launch arguments are not files to put away
        main.sorting.add(files)
        main.show(.sorting)
    }

    /// Files dropped on the Dock icon (or opened with the app): a proposal of where to put them.
    func application(_ application: NSApplication, open urls: [URL]) {
        putAway(urls)
    }

    /// The first launch opens the window so you see where everything is; afterwards the window opens
    /// from the Dock or the menu, the panel from the shortcut. `-FIQuery "text"` asks in the window;
    /// `-FISection photos|people|…` opens that page (with `-FIPhotoImage path` for photos).
    private func showOnLaunch() {
        let defaults = UserDefaults.standard
        if let raw = defaults.string(forKey: "FISection"), let section = AppSection(rawValue: raw) {
            if let image = defaults.string(forKey: "FIPhotoImage") { main.photos.load(URL(fileURLWithPath: image)) }
            DispatchQueue.main.async { self.main.show(section) }
            return
        }
        let query = defaults.string(forKey: "FIQuery")
        guard !defaults.bool(forKey: "launchedBefore") || query != nil else { return }
        defaults.set(true, forKey: "launchedBefore")
        DispatchQueue.main.async {
            self.main.show(.search)
            // "fatture >> solo del 2019": a search and its refinements, asked one after the other
            let questions = (query ?? "").components(separatedBy: ">>").map { $0.trimmingCharacters(in: .whitespaces) }
            if let first = questions.first, !first.isEmpty {
                self.store.ask(first)
                questions.dropFirst().forEach { self.store.ask($0, refine: true) }
            }
        }
    }

    /// Click on the Dock icon: the window.
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        main.show()
        return false
    }

    /// Right click on the Dock icon: straight to a page.
    func applicationDockMenu(_ sender: NSApplication) -> NSMenu? {
        let menu = NSMenu()
        for section in AppSection.allCases {
            let item = NSMenuItem(title: section.title, action: #selector(dockSection(_:)), keyEquivalent: "")
            item.representedObject = section.rawValue
            item.target = self
            menu.addItem(item)
        }
        return menu
    }

    @objc private func dockSection(_ item: NSMenuItem) {
        guard let raw = item.representedObject as? String, let section = AppSection(rawValue: raw) else { return }
        main.show(section)
    }

    func applicationWillTerminate(_ notification: Notification) {
        store.stop()   // the engine saves the encrypted index before it exits
    }
}
