import AppKit
import Combine

/// Wires the pieces together: engine (through the store), global shortcut, panel, Finder Services,
/// notifications.
final class AppDelegate: NSObject, NSApplicationDelegate {
    let store = SearchStore()
    let preferences = Preferences()
    lazy var panel = SearchPanelController(store: store)

    private let hotKey = HotKey()
    private let services = ServiceProvider()
    private let notifier = Notifier()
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

        services.onFiles = { [weak self] urls in
            self?.store.handleDropped(urls)
            self?.panel.show()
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
    /// shortcut or the menu bar open it. `-FIQuery "text"` (command line) opens it with a question.
    private func showOnFirstLaunch() {
        let defaults = UserDefaults.standard
        let query = defaults.string(forKey: "FIQuery")
        guard !defaults.bool(forKey: "launchedBefore") || query != nil else { return }
        defaults.set(true, forKey: "launchedBefore")
        panel.show()
        if let query { store.query = query }
    }

    func applicationWillTerminate(_ notification: Notification) {
        store.stop()   // the engine saves the encrypted index before it exits
    }
}
