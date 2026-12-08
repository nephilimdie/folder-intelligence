import SwiftUI

/// The people in your photos: faces to name, people already named, their photos.
/// Face recognition starts only when you turn it on, and everything stays on this Mac.
struct PeopleView: View {
    @ObservedObject var store: PhotosStore
    let preview: ([FileHit], Int) -> Void

    @State private var confirmForget = false
    private let columns = [GridItem(.adaptive(minimum: 150, maximum: 180), spacing: 16)]

    var body: some View {
        Group {
            if !store.facesEnabled {
                intro
            } else if let person = store.shownPerson {
                photos(of: person)
            } else if let group = store.shownGroup {
                GroupPage(store: store, group: group, preview: preview)
            } else {
                overview
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .overlay(alignment: .bottom) {   // "Hidden · Undo", right after hiding a face
            if let hidden = store.lastHidden {
                HStack(spacing: 12) {
                    Text(String(localized: "Face hidden (\(hidden.photos) photos)."))
                        .font(.system(size: 13)).foregroundStyle(Palette.ink)
                    Button(String(localized: "Undo")) { store.restoreIgnored(hidden) }
                    Button { store.lastHidden = nil } label: { Image(systemName: "xmark") }
                        .buttonStyle(.borderless)
                }
                .padding(.horizontal, 16)
                .padding(.vertical, 10)
                .background(Palette.lifted, in: Capsule())
                .overlay { Capsule().strokeBorder(Palette.liftedEdge) }
                .shadow(color: .black.opacity(0.15), radius: 8, y: 3)
                .padding(.bottom, 18)
            }
        }
        .onAppear { store.refreshPeople() }
        .sheet(isPresented: Binding(get: { store.facePreview != nil }, set: { if !$0 { store.facePreview = nil } })) {
            FacePreview(files: store.personPhotos, index: $store.facePreview)
        }
        .sheet(item: $store.assigning) { file in AssignSheet(store: store, file: file) }
    }

    private var intro: some View {
        VStack(spacing: 14) {
            Image(systemName: "person.crop.square.badge.camera")
                .font(.system(size: 38, weight: .light))
                .foregroundStyle(Palette.muted)
            Text(String(localized: "Find the people in your photos"))
                .font(.system(size: 18, weight: .semibold))
                .foregroundStyle(Palette.ink)
            Text(String(localized: "The same face across your photos becomes one person: give it a name once, then search “photos of Marco”. Everything happens on this Mac; face prints stay encrypted in the index. The first time, two small open-source models are downloaded."))
                .font(.system(size: 13))
                .foregroundStyle(Palette.muted)
                .multilineTextAlignment(.center)
                .frame(maxWidth: 440)
            Button(String(localized: "Turn on face recognition")) { store.enableFaces(true) }
                .buttonStyle(.borderedProminent)
                .controlSize(.large)
        }
        .padding(40)
    }

    private var overview: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 26) {
                FaceAnalysisStatus(store: store)
                if !store.people.isEmpty {
                    section(String(localized: "With a name"), String(localized: "Click someone to see their photos."))
                    LazyVGrid(columns: columns, spacing: 18) {
                        ForEach(store.people) { person in
                            Button { store.show(person) } label: { card(person) }
                                .buttonStyle(.plain)
                        }
                    }
                }
                if !store.groups.isEmpty {
                    section(String(localized: "Who is it?"),
                            String(localized: "Point at a face and choose Name…, or click it to see its photos."))
                    LazyVGrid(columns: columns, spacing: 18) {
                        ForEach(store.groups) { GroupCard(store: store, group: $0) }
                    }
                }
                if store.groups.isEmpty && store.people.isEmpty && store.pending == 0 && store.analysisJob == nil {
                    Text(String(localized: "No faces found yet. Index a folder with photos and come back."))
                        .font(.system(size: 13))
                        .foregroundStyle(Palette.muted)
                }
                if !store.hiddenGroups.isEmpty {
                    DisclosureGroup(String(localized: "Hidden faces (\(store.hiddenGroups.count))")) {
                        LazyVGrid(columns: columns, spacing: 14) {
                            ForEach(store.hiddenGroups) { group in
                                VStack(spacing: 6) {
                                    PortraitView(store: store, group: group.id, size: 64)
                                    Text(String(localized: "\(group.photos) photos"))
                                        .font(.system(size: 11)).monospacedDigit().foregroundStyle(Palette.muted)
                                    Button(String(localized: "Restore")) { store.restoreIgnored(group) }
                                        .controlSize(.small)
                                }
                            }
                        }
                        .padding(.top, 8)
                        Button(String(localized: "Restore all")) { store.restoreIgnored() }
                            .buttonStyle(.borderless)
                            .font(.system(size: 12))
                    }
                    .font(.system(size: 13, weight: .semibold))
                    .foregroundStyle(Palette.ink)
                }
                ContactSourcesView(book: store.contactsBook, refresh: store.loadContacts)
                    .padding(.top, 8)
                HStack(spacing: 12) {
                    Button(String(localized: "Turn off")) { store.enableFaces(false) }
                    Button(String(localized: "Delete face data…"), role: .destructive) { confirmForget = true }
                }
                .padding(.top, 8)
            }
            .padding(24)
        }
        .confirmationDialog(String(localized: "Delete every face and name?"), isPresented: $confirmForget) {
            Button(String(localized: "Delete face data"), role: .destructive) { store.forgetFaces() }
            Button(String(localized: "Cancel"), role: .cancel) {}
        } message: {
            Text(String(localized: "Photos are not touched; only the recognised faces and the names you gave are deleted, and recognition is turned off."))
        }
    }

    private func section(_ title: String, _ note: String) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(title).font(.system(size: 15, weight: .semibold)).foregroundStyle(Palette.ink)
            Text(note).font(.system(size: 12)).foregroundStyle(Palette.muted)
        }
    }

    private func card(_ person: PersonItem) -> some View {
        VStack(spacing: 8) {
            PortraitView(store: store, person: person.id, size: 92)
            Text(person.name)
                .font(.system(size: 13, weight: .semibold))
                .foregroundStyle(Palette.ink)
                .lineLimit(1)
            Text(String(localized: "\(person.photos) photos"))
                .font(.system(size: 11.5)).monospacedDigit()
                .foregroundStyle(Palette.muted)
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 8)
        .contentShape(Rectangle())
        .accessibilityElement(children: .combine)
    }

    private func photos(of person: PersonItem) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            PersonHeader(store: store, person: person)
            Text(String(localized: "Choose a photo and use “Not \(person.name)” if it was recognised by mistake."))
                .font(.system(size: 12))
                .foregroundStyle(Palette.muted)
                .padding(.horizontal, 20)
            PhotoGrid(files: store.personPhotos, preview: { _, index in store.facePreview = index }, findPhoto: { file in
                store.tab = .search
                store.load(file.url)
            }, remove: (String(localized: "Not \(person.name)"), { store.remove($0, from: person) }),
            owner: (person.name, store.people, { file, other in store.assign(file, to: other) },
                    { store.assigning = $0 }))
        }
    }
}
