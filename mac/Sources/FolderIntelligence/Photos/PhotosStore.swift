import AppKit
import Combine

/// The "Photos and people" window: search with a photo (or a piece of it), and the people in your
/// photos. Talks to the engine through the search store's private channel.
final class PhotosStore: ObservableObject {
    enum Tab: String, CaseIterable, Identifiable {
        case search, people
        var id: String { rawValue }
    }

    @Published var tab: Tab = .search
    // search with a photo
    @Published private(set) var reference: URL?
    @Published var crop: CGRect?                      // 0…1 inside the photo; nil = the whole photo
    @Published private(set) var searchJob: String?
    @Published private(set) var progress: EngineJob.Progress?
    @Published private(set) var results: [FileHit] = []
    @Published private(set) var message: String?
    // people
    @Published private(set) var facesEnabled = false
    @Published private(set) var pending = 0
    @Published private(set) var ignored = 0
    @Published private(set) var hiddenGroups: [FaceGroupItem] = []
    /// The face just hidden, for "Hidden · Undo".
    @Published var lastHidden: FaceGroupItem?
    @Published private(set) var people: [PersonItem] = []
    @Published private(set) var groups: [FaceGroupItem] = []
    @Published var portraits: [String: NSImage] = [:]
    @Published var shownPerson: PersonItem?
    @Published var shownGroup: FaceGroupItem?
    /// The person's photo shown large with the face circled (index in personPhotos).
    @Published var facePreview: Int?
    /// The photo whose face goes to someone not named yet ("Someone else…").
    @Published var assigning: FileHit?
    @Published var personPhotos: [FileHit] = []
    @Published private(set) var background: BackgroundWork?
    @Published private(set) var waitingReason = ""
    @Published private(set) var analysisJob: String?
    @Published private(set) var analysis: EngineJob.Progress?
    // a person's page: contacts to link, faces to choose the reference photo from
    @Published var contacts: [ContactItem] = []
    @Published var contactsDenied = false
    @Published var personFaces: [(face: Int, image: NSImage)] = []
    /// The Mac's Contacts and the imported ones (a Google export), suggested while naming a face.
    lazy var contactsBook = ContactsBook { [weak self] method, params, reply in
        self?.engine.request(method, params, reply: reply)
    }
    /// The Contacts page; after a change the names offered in People are read again.
    lazy var addressBook = AddressBookStore(request: { [weak self] method, params, reply in
        self?.engine.request(method, params, reply: reply)
    }, changed: { [weak self] in self?.loadContacts() })

    let engine: SearchStore
    private var portraitTries: [String: Int] = [:]
    private var pasted: URL?
    private var subscriptions = Set<AnyCancellable>()

    init(engine: SearchStore) {
        self.engine = engine
        engine.jobDoneListeners.append { [weak self] job in self?.jobDone(job) }
        engine.$jobs
            .sink { [weak self] jobs in
                guard let self else { return }
                if let id = self.searchJob { self.progress = jobs.first { $0.id == id }?.progress ?? self.progress }
                if let id = self.analysisJob, let live = jobs.first(where: { $0.id == id })?.progress {
                    let grew = (live.done ?? 0) / 40 != (self.analysis?.done ?? 0) / 40
                    self.analysis = live
                    if grew { self.refreshPeople() }   // new faces appear while it works
                }
            }
            .store(in: &subscriptions)
        engine.$idleReason
            .sink { [weak self] reason in self?.waitingReason = reason }
            .store(in: &subscriptions)
        engine.$background
            .sink { [weak self] work in
                guard let self else { return }
                self.background = work
                if work?.phase == "people", let done = work?.done, done % 40 == 0 { self.refreshPeople() }
            }
            .store(in: &subscriptions)
    }

    var isSearching: Bool { searchJob != nil }

    // MARK: - Search with a photo

    func load(_ url: URL) {
        reference = url
        crop = nil
        results = []
        message = nil
    }

    /// A picture pasted or dragged in as data (a screenshot, an image from a web page): kept in a
    /// private temporary file only while it is the photo being searched.
    func load(image: NSImage) {
        guard let tiff = image.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff),
              let png = rep.representation(using: .png, properties: [:]) else { return }
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("fi-pasted-\(UUID().uuidString).png")
        guard FileManager.default.createFile(atPath: url.path, contents: png,
                                             attributes: [.posixPermissions: 0o600]) else { return }
        forgetPasted()
        pasted = url
        load(url)
    }

    func clear() {
        forgetPasted()
        reference = nil
        crop = nil
        results = []
        message = nil
    }

    func search() {
        guard let reference, searchJob == nil else { return }
        var params: [String: Any] = ["path": reference.path]
        if let crop { params["crop"] = [crop.minX, crop.minY, crop.width, crop.height] }
        results = []
        message = nil
        progress = nil
        searchJob = "…"
        engine.request("find_photo", params) { [weak self] result in
            switch result {
            case .success(let reply): self?.searchJob = reply["job"] as? String
            case .failure(let error): self?.searchJob = nil; self?.message = error.message
            }
        }
    }

    func cancelSearch() {
        if let searchJob { engine.cancel(searchJob) }
    }

    private func jobDone(_ job: EngineJob) {
        if job.id == analysisJob {
            analysisJob = nil
            analysis = nil
            refreshPeople()
            return
        }
        guard job.id == searchJob else { return }
        searchJob = nil
        progress = nil
        results = job.results?.items ?? []
        message = job.text
    }

    private func forgetPasted() {
        if let pasted { try? FileManager.default.removeItem(at: pasted) }
        pasted = nil
    }

    // MARK: - People

    /// A wrong face, or one that cannot be recognised: it goes away, and similar faces found later
    /// join it instead of showing up again.
    func ignore(_ group: FaceGroupItem) {
        lastHidden = group
        groups.removeAll { $0.id == group.id }
        if shownGroup?.id == group.id { shownGroup = nil }
        engine.request("people_ignore", ["group": group.id]) { [weak self] result in
            guard case .success(let reply) = result else { return }
            self?.apply(reply)
        }
    }

    /// Puts a hidden face back in the list (or all of them, with no face).
    func restoreIgnored(_ group: FaceGroupItem? = nil) {
        if group == nil || group?.id == lastHidden?.id { lastHidden = nil }
        var params: [String: Any] = [:]
        if let group { params["group"] = group.id }
        engine.request("people_restore", params) { [weak self] result in
            guard case .success(let reply) = result else { return }
            self?.apply(reply)
        }
    }

    func refreshPeople() {
        engine.request("people") { [weak self] result in
            guard case .success(let reply) = result else { return }
            self?.apply(reply)
        }
    }

    /// "Analyze now": every photo still waiting, right away, with real progress and Stop.
    func analyzeNow() {
        guard analysisJob == nil else { return }
        analysisJob = "…"
        engine.request("people_analyze") { [weak self] result in
            switch result {
            case .success(let reply): self?.analysisJob = reply["job"] as? String
            case .failure: self?.analysisJob = nil
            }
        }
    }

    func stopAnalysis() {
        if let analysisJob { engine.cancel(analysisJob) }
    }

    func enableFaces(_ on: Bool) {
        engine.request("people_enable", ["on": on]) { [weak self] result in
            guard case .success(let reply) = result else { return }
            self?.apply(reply)
        }
    }

    func forgetFaces() {
        engine.request("people_forget") { [weak self] _ in
            self?.portraits = [:]
            self?.shownPerson = nil
            self?.refreshPeople()
        }
    }

    /// Names a face; with a contact chosen from the suggestions, the person is linked to it.
    func name(_ group: FaceGroupItem, _ name: String, contact: ContactItem? = nil) {
        let trimmed = (contact?.name ?? name).trimmingCharacters(in: .whitespaces)
        guard !trimmed.isEmpty else { return }
        var params: [String: Any] = ["group": group.id, "name": trimmed]
        if let contact { params["contact"] = contact.id }
        engine.request("people_name", params) { [weak self] _ in
            if self?.shownGroup?.id == group.id { self?.shownGroup = nil }   // named: back to everyone
            self?.refreshPeople()
        }
    }

    func show(_ person: PersonItem?) {
        shownPerson = person
        shownGroup = nil
        personPhotos = []
        guard let person else { return }
        engine.request("people_photos", ["person": person.id]) { [weak self] result in
            guard case .success(let reply) = result, self?.shownPerson?.id == person.id else { return }
            self?.personPhotos = JSONBridge.decode([FileHit].self, from: reply["items"]) ?? []
        }
    }

    static func key(person: Int? = nil, group: Int? = nil) -> String {
        person.map { "p\($0)" } ?? "g\(group ?? -1)"
    }

    /// Loaded once per face (from a view's task): the engine crops it in memory, nothing goes to disk.
    func loadPortrait(person: Int? = nil, group: Int? = nil) {
        let key = Self.key(person: person, group: group)
        guard portraits[key] == nil else { return }
        portraits[key] = NSImage()   // asked once
        var params: [String: Any] = [:]
        if let person { params["person"] = person } else if let group { params["group"] = group }
        engine.request("face", params) { [weak self] result in
            guard case .success(let reply) = result, let text = reply["jpeg"] as? String,
                  let data = Data(base64Encoded: text), let image = NSImage(data: data) else {
                // not ready yet (engine starting, busy): forget the attempt so the portrait is asked again
                DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                    guard let self, (self.portraitTries[key] ?? 0) < 3, self.portraits[key]?.size == .zero else { return }
                    self.portraitTries[key, default: 0] += 1
                    self.portraits[key] = nil
                    self.loadPortrait(person: person, group: group)
                }
                return
            }
            self?.portraits[key] = image
        }
    }

    private func apply(_ reply: [String: Any]) {
        facesEnabled = reply["enabled"] as? Bool ?? false
        pending = reply["pending"] as? Int ?? 0
        ignored = reply["ignored"] as? Int ?? 0
        hiddenGroups = JSONBridge.decode([FaceGroupItem].self, from: reply["ignored_groups"]) ?? []
        people = JSONBridge.decode([PersonItem].self, from: reply["people"]) ?? []
        groups = JSONBridge.decode([FaceGroupItem].self, from: reply["groups"]) ?? []
    }
}
