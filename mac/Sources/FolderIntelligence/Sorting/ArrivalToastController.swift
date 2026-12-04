import AppKit
import Combine
import SwiftUI

/// Shows the pop-up for arrived files at the top right of the screen, above other apps but without
/// taking the keyboard from them; it hides itself once nothing is left to decide.
final class ArrivalToastController {
    private let store: SortingStore
    private let model = ArrivalToastModel()
    private var panel: NSPanel?
    private var hosting: NSHostingView<ArrivalToast>?
    private var subscriptions = Set<AnyCancellable>()
    var openPage: () -> Void = {}

    init(store: SortingStore) {
        self.store = store
        store.$arrivals
            .sink { [weak self] arrivals in self?.update(arrivals) }
            .store(in: &subscriptions)
    }

    /// A proposal is ready for a file that arrived on its own.
    func announce(_ arrival: Arrival) {
        guard !model.ids.contains(arrival.id) else { return }
        model.ids.append(arrival.id)
        show()
    }

    private func update(_ arrivals: [Arrival]) {
        // decided (moved a few seconds ago, left) or gone: off the pop-up
        let keep = model.ids.filter { id in
            guard let arrival = arrivals.first(where: { $0.id == id }) else { return false }
            switch arrival.state {
            case .ready, .moving: return true
            case .moved:
                DispatchQueue.main.asyncAfter(deadline: .now() + 2.5) { [weak self] in self?.drop(id) }
                return true
            default: return false
            }
        }
        if keep != model.ids { model.ids = keep }
        if model.ids.isEmpty { hide() } else { resize() }
    }

    private func drop(_ id: UUID) {
        model.ids.removeAll { $0 == id }
        if model.ids.isEmpty { hide() } else { resize() }
    }

    func hide() {
        model.ids = []
        panel?.orderOut(nil)
    }

    private func show() {
        let panel = self.panel ?? makePanel()
        resize()
        panel.orderFrontRegardless()
    }

    private func resize() {
        guard let panel, let hosting else { return }
        DispatchQueue.main.async {
            let size = hosting.fittingSize
            guard let screen = NSScreen.main?.visibleFrame, size.height > 0 else { return }
            panel.setFrame(NSRect(x: screen.maxX - size.width - 12, y: screen.maxY - size.height - 12,
                                  width: size.width, height: size.height), display: true)
        }
    }

    private func makePanel() -> NSPanel {
        let panel = ToastPanel(contentRect: NSRect(x: 0, y: 0, width: 380, height: 160),
                            styleMask: [.nonactivatingPanel, .borderless], backing: .buffered, defer: true)
        panel.isFloatingPanel = true
        panel.level = .floating
        panel.hidesOnDeactivate = false
        panel.backgroundColor = .clear
        panel.isOpaque = false
        panel.hasShadow = true
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        let hosting = NSHostingView(rootView: ArrivalToast(store: store, model: model,
                                                           openPage: { [weak self] in self?.openPage() },
                                                           close: { [weak self] in self?.hide() }))
        panel.contentView = hosting
        self.panel = panel
        self.hosting = hosting
        return panel
    }
}
