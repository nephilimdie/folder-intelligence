import AppKit
import Contacts

/// The Contacts page: what the engine found in the Mac's address book and the changes you choose.
/// Every change is copied first and goes to History; the last one can be undone right here.
final class AddressBookStore: ObservableObject {
    typealias Request = (String, [String: Any], @escaping EngineClient.Reply) -> Void

    @Published private(set) var scan: BookScan?
    @Published private(set) var scanning = false
    @Published private(set) var working = false
    @Published private(set) var importSteps: [ImportStepItem]?
    @Published private(set) var importFile: URL?
    /// The last change, with what it did: "3 contacts merged" · Undo.
    @Published private(set) var lastChange: (operation: String, text: String)?
    @Published private(set) var error: String?
    @Published private(set) var backups: [BackupItem] = []
    @Published private(set) var restorePlan: (backup: String, plan: RestorePlanItem)?
    private let request: Request
    private let changed: () -> Void
    private var retries = 0

    init(request: @escaping Request, changed: @escaping () -> Void = {}) {
        self.request = request
        self.changed = changed
    }

    func refresh() {
        guard !scanning else { return }
        scanning = true
        request("book_scan", [:]) { [weak self] result in
            self?.scanning = false
            self?.apply(result)
        }
    }

    /// macOS asks once; then the page reads the address book.
    func allowAccess() {
        CNContactStore().requestAccess(for: .contacts) { granted, _ in
            DispatchQueue.main.async {
                if granted {
                    self.refresh()
                } else if let url = URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_Contacts") {
                    NSWorkspace.shared.open(url)
                }
            }
        }
    }

    func merge(_ groups: [DuplicateGroupItem]) {
        change("book_merge", ["keys": groups.map(\.key)],
               String(localized: "\(groups.count) people merged"))
    }

    func ignore(_ group: DuplicateGroupItem) {
        change("book_ignore", ["key": group.key], nil)
    }

    func fix(_ fixes: [CardFixItem]) {
        change("book_fix", ["ids": fixes.map(\.id), "kinds": Array(Set(fixes.map(\.kind)))],
               String(localized: "\(fixes.count) contacts fixed"))
    }

    func usePhoto(_ proposal: ContactPhotoProposal) {
        change("book_photo", ["person": proposal.person], String(localized: "Photo added to \(proposal.name)"))
    }

    /// A .vcf you chose (a Google Contacts export): first the plan, nothing changes yet.
    func planImport(_ url: URL) {
        working = true
        request("book_import_plan", ["path": url.path]) { [weak self] result in
            guard let self else { return }
            self.working = false
            switch result {
            case .success(let reply):
                self.importFile = url
                self.importSteps = JSONBridge.decode([ImportStepItem].self, from: reply["steps"]) ?? []
            case .failure(let failure):
                self.error = failure.message
            }
        }
    }

    func applyImport() {
        guard let url = importFile, let steps = importSteps else { return }
        change("book_import", ["path": url.path], String(localized: "\(steps.count) contacts imported"))
        cancelImport()
    }

    func cancelImport() {
        importSteps = nil
        importFile = nil
    }

    func undoLast() {
        guard let last = lastChange else { return }
        working = true
        request("undo", ["id": last.operation]) { [weak self] _ in
            self?.working = false
            self?.lastChange = nil
            self?.refresh()
            self?.changed()
        }
    }

    func loadBackups() {
        request("book_backups", [:]) { [weak self] result in
            guard case .success(let reply) = result else { return }
            self?.backups = JSONBridge.decode([BackupItem].self, from: reply["backups"]) ?? []
        }
    }

    /// What putting this copy back would do; nothing changes yet.
    func planRestore(_ backup: BackupItem) {
        restorePlan = nil
        request("book_restore_plan", ["name": backup.name]) { [weak self] result in
            switch result {
            case .success(let reply):
                if let plan = JSONBridge.decode(RestorePlanItem.self, from: reply) { self?.restorePlan = (backup.name, plan) }
            case .failure(let failure):
                self?.error = failure.message
            }
        }
    }

    func restore(_ backup: BackupItem) {
        change("book_restore", ["name": backup.name], String(localized: "Contacts put back as on \(backup.day)"))
        restorePlan = nil
    }

    func exportBackup(_ backup: BackupItem, to url: URL) {
        request("book_backup_export", ["name": backup.name, "path": url.path]) { [weak self] result in
            if case .failure(let failure) = result { self?.error = failure.message }
        }
    }

    /// A copy of the whole address book you keep: a .vcf that Contacts can read back.
    func export(to url: URL) {
        request("book_export", ["path": url.path]) { [weak self] result in
            if case .failure(let failure) = result { self?.error = failure.message }
        }
    }

    private func change(_ method: String, _ params: [String: Any], _ done: String?) {
        working = true
        error = nil
        request(method, params) { [weak self] result in
            guard let self else { return }
            self.working = false
            if case .success(let reply) = result, let done {
                let operation = reply["operation"] as? String
                self.lastChange = operation.map { ($0, done) }
                self.changed()
            }
            self.apply(result)
        }
    }

    private func apply(_ result: Result<[String: Any], EngineClient.EngineError>) {
        switch result {
        case .success(let reply):
            guard let found = JSONBridge.decode(BookScan.self, from: reply) else { return }
            // the engine, just started, can see the permission late: the app has it, so read again
            if !found.available, CNContactStore.authorizationStatus(for: .contacts) == .authorized, retries < 5 {
                retries += 1
                DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { self.refresh() }
                return
            }
            retries = 0
            scan = found
        case .failure(let failure):
            error = failure.message
        }
    }
}
