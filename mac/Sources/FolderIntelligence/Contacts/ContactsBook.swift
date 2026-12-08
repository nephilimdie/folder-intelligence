import AppKit

/// Every contact the app can suggest, from all sources: the Mac's Contacts first, then the ones
/// imported from a file (a Google Contacts export, kept encrypted by the engine). The same name from
/// two sources appears once. Used to suggest names while you type "Who is it?".
final class ContactsBook: ObservableObject {
    typealias Request = (String, [String: Any], @escaping EngineClient.Reply) -> Void

    @Published private(set) var contacts: [ContactItem] = []
    @Published private(set) var macCount = 0
    @Published private(set) var macDenied = false
    @Published private(set) var macLoaded = false
    @Published private(set) var sources: [ContactSourceCount] = []
    private var mac: [ContactItem]?
    private var imported: [ContactItem] = []
    private var loading = false
    private let request: Request

    init(request: @escaping Request) {
        self.request = request
    }

    /// Asks for the Mac's Contacts the first time, then reads both sources in the background.
    func load(_ done: @escaping ([ContactItem]?) -> Void) {
        if mac != nil { done(contacts); return }
        guard !loading else { return }
        loading = true
        AppleContactsReader.read { [weak self] found in
            DispatchQueue.main.async {
                guard let self else { return }
                self.mac = found ?? []
                self.macDenied = found == nil
                self.macCount = found?.count ?? 0
                self.macLoaded = true
                self.loadImported {
                    self.loading = false
                    done(self.macDenied && self.contacts.isEmpty ? nil : self.contacts)
                }
            }
        }
    }

    /// The imported contacts as the engine has them (after an import or a removal too).
    func loadImported(_ done: @escaping () -> Void = {}) {
        request("contacts_imported", [:]) { [weak self] result in
            guard let self else { return }
            if case .success(let reply) = result { self.apply(reply) }
            done()
        }
    }

    /// A .vcf file you chose: the engine reads the names and keeps them. Reports how many it found.
    func importFile(_ url: URL, done: @escaping (Int?) -> Void) {
        request("contacts_import", ["path": url.path]) { [weak self] result in
            guard let self else { return }
            switch result {
            case .success(let reply):
                self.apply(reply)
                done(reply["found"] as? Int)
            case .failure:
                done(nil)
            }
        }
    }

    func forget(_ source: ContactSourceCount) {
        request("contacts_forget", ["label": source.label]) { [weak self] result in
            if case .success(let reply) = result { self?.apply(reply) }
        }
    }

    /// Contacts whose name (or number, or email) contains every word typed, best matches first.
    func matches(_ text: String, limit: Int = 4) -> [ContactItem] {
        let words = Self.fold(text).split(separator: " ")
        guard !words.isEmpty else { return [] }
        let digits = text.filter(\.isNumber)
        return contacts
            .filter { contact in
                let name = Self.fold(contact.name)
                return words.allSatisfy { name.contains($0) }
                    || contact.details.contains { Self.fold($0).contains(Self.fold(text)) }
                    || (digits.count >= 3 && contact.details.contains { $0.filter(\.isNumber).contains(digits) })
            }
            .sorted { Self.fold($0.name).hasPrefix(words[0]) && !Self.fold($1.name).hasPrefix(words[0]) }
            .prefix(limit)
            .map { $0 }
    }

    private func apply(_ reply: [String: Any]) {
        let rows = reply["contacts"] as? [[String: Any]] ?? []
        imported = rows.compactMap { row in
            guard let id = row["id"] as? String, let name = row["name"] as? String else { return nil }
            return ContactItem(id: id, name: name, image: nil, source: row["source"] as? String)
        }
        sources = JSONBridge.decode([ContactSourceCount].self, from: reply["sources"]) ?? []
        merge()
    }

    /// Every contact of the Mac (two "Marco" are two people); an imported one only when the Mac
    /// has nobody with that name.
    private func merge() {
        let onMac = Set((mac ?? []).map { Self.fold($0.name) })
        var seen = Set<String>()
        let extra = imported.filter { !onMac.contains(Self.fold($0.name)) && seen.insert(Self.fold($0.name)).inserted }
        contacts = ((mac ?? []) + extra)
            .sorted { $0.name.localizedStandardCompare($1.name) == .orderedAscending }
    }

    private static func fold(_ text: String) -> String {
        text.folding(options: [.caseInsensitive, .diacriticInsensitive], locale: nil)
            .split(whereSeparator: \.isWhitespace).joined(separator: " ")
    }
}
