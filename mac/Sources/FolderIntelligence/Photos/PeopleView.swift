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
            } else {
                overview
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .onAppear { store.refreshPeople() }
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
                .tint(Palette.ink)
                .controlSize(.large)
        }
        .padding(40)
    }

    private var overview: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 26) {
                if store.pending > 0 {
                    Label(String(localized: "Still looking at \(store.pending) photos: I read them while the Mac is free."),
                          systemImage: "hourglass")
                        .font(.system(size: 12.5))
                        .foregroundStyle(Palette.muted)
                }
                if !store.groups.isEmpty {
                    section(String(localized: "Who is it?"),
                            String(localized: "Type a name and press ↵. Names of your contacts are linked to them."))
                    LazyVGrid(columns: columns, spacing: 18) {
                        ForEach(store.groups) { GroupCard(store: store, group: $0) }
                    }
                }
                if !store.people.isEmpty {
                    section(String(localized: "People"), String(localized: "Click someone to see their photos."))
                    LazyVGrid(columns: columns, spacing: 18) {
                        ForEach(store.people) { person in
                            Button { store.show(person) } label: { card(person) }
                                .buttonStyle(.plain)
                        }
                    }
                }
                if store.groups.isEmpty && store.people.isEmpty && store.pending == 0 {
                    Text(String(localized: "No faces found yet. Index a folder with photos and come back."))
                        .font(.system(size: 13))
                        .foregroundStyle(Palette.muted)
                }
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
                .font(.system(size: 11.5, design: .monospaced))
                .foregroundStyle(Palette.muted)
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 8)
        .contentShape(Rectangle())
        .accessibilityElement(children: .combine)
    }

    private func photos(of person: PersonItem) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 14) {
                Button { store.show(nil) } label: { Label(String(localized: "People"), systemImage: "chevron.left") }
                    .buttonStyle(.borderless)
                PortraitView(store: store, person: person.id, size: 44)
                VStack(alignment: .leading, spacing: 2) {
                    Text(person.name).font(.system(size: 15, weight: .semibold)).foregroundStyle(Palette.ink)
                    Text(String(localized: "\(person.photos) photos"))
                        .font(.system(size: 11.5, design: .monospaced)).foregroundStyle(Palette.muted)
                }
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 14)
            PhotoGrid(files: store.personPhotos, preview: preview, findPhoto: { file in
                store.tab = .search
                store.load(file.url)
            })
        }
    }
}
