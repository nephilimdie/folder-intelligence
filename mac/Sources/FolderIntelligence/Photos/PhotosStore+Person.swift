import AppKit

/// A person's page: link to a contact, choose the reference photo, take off a wrong photo.
extension PhotosStore {
    /// Reads Contacts (macOS asks the first time). Called when you start naming or linking someone.
    func loadContacts() {
        contactsBook.load { [weak self] found in
            guard let self else { return }
            if let found { self.contacts = found; self.contactsDenied = false } else { self.contactsDenied = true }
        }
    }

    func link(_ person: PersonItem, to contact: ContactItem?) {
        var params: [String: Any] = ["person": person.id, "contact": contact?.id ?? ""]
        if let contact { params["name"] = contact.name }
        engine.request("people_link", params) { [weak self] _ in
            guard let self else { return }
            self.refreshPeople()
            self.shownPerson = PersonItem(id: person.id, name: contact?.name ?? person.name, photos: person.photos,
                                          kind: person.kind, contact: contact != nil)
        }
    }

    /// The person's clearest faces, the current reference photo first.
    func loadFaces(of person: PersonItem) {
        personFaces = []
        engine.request("people_faces", ["person": person.id]) { [weak self] result in
            guard case .success(let reply) = result, let rows = reply["faces"] as? [[String: Any]] else { return }
            self?.personFaces = rows.compactMap { row in
                guard let face = row["face"] as? Int, let text = row["jpeg"] as? String,
                      let data = Data(base64Encoded: text), let image = NSImage(data: data) else { return nil }
                return (face, image)
            }
        }
    }

    func setPortrait(_ person: PersonItem, face: Int) {
        engine.request("people_portrait", ["person": person.id, "face": face]) { [weak self] result in
            guard let self, case .success = result else { return }
            let key = Self.key(person: person.id)
            self.portraits[key] = nil
            self.loadPortrait(person: person.id)
            self.loadFaces(of: person)
        }
    }

    /// The photos of a face that has no name yet.
    func show(group: FaceGroupItem?) {
        shownPerson = nil
        shownGroup = group
        personPhotos = []
        guard let group else { return }
        engine.request("people_photos", ["group": group.id]) { [weak self] result in
            guard case .success(let reply) = result, self?.shownGroup?.id == group.id else { return }
            self?.personPhotos = JSONBridge.decode([FileHit].self, from: reply["items"]) ?? []
        }
    }

    /// This face is not in that photo (for a face without a name yet).
    func remove(_ file: FileHit, from group: FaceGroupItem) {
        personPhotos.removeAll { $0.path == file.path }
        engine.request("people_remove", ["group": group.id, "path": file.path]) { [weak self] _ in
            guard let self else { return }
            self.portraits[Self.key(group: group.id)] = nil
            self.loadPortrait(group: group.id)
            self.refreshPeople()
        }
    }

    /// The face in this photo is someone else's: a named person, or a new one (name, contact).
    func assign(_ file: FileHit, to person: PersonItem? = nil, name: String? = nil, contact: ContactItem? = nil) {
        var params: [String: Any] = ["path": file.path]
        if let shownPerson { params["person"] = shownPerson.id } else if let shownGroup { params["group"] = shownGroup.id } else { return }
        if let person { params["to"] = person.id } else {
            guard let name = (contact?.name ?? name)?.trimmingCharacters(in: .whitespaces), !name.isEmpty else { return }
            params["name"] = name
            if let contact { params["contact"] = contact.id }
        }
        personPhotos.removeAll { $0.path == file.path }
        engine.request("people_assign", params) { [weak self] _ in
            guard let self else { return }
            if let shown = self.shownPerson { self.portraits[Self.key(person: shown.id)] = nil; self.loadPortrait(person: shown.id) }
            if let shown = self.shownGroup { self.portraits[Self.key(group: shown.id)] = nil; self.loadPortrait(group: shown.id) }
            self.refreshPeople()
        }
    }

    /// The algorithm got it wrong: this person is not in this photo. It will not be put back.
    func remove(_ file: FileHit, from person: PersonItem) {
        personPhotos.removeAll { $0.path == file.path }
        engine.request("people_remove", ["person": person.id, "path": file.path]) { [weak self] _ in
            guard let self else { return }
            self.portraits[Self.key(person: person.id)] = nil
            self.loadPortrait(person: person.id)
            self.refreshPeople()
        }
    }
}
