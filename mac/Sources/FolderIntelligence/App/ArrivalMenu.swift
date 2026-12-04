import SwiftUI

/// In the menu bar menu, the files waiting to be put away: each with "Move to …", another folder,
/// or leave it where it is.
struct ArrivalMenu: View {
    @ObservedObject var sorting: SortingStore
    let openPage: () -> Void

    private var waiting: [Arrival] { sorting.arrivals.filter { $0.state == .ready } }

    var body: some View {
        if !waiting.isEmpty {
            Text(String(localized: "To put away"))
            ForEach(waiting.prefix(6)) { arrival in
                Menu(arrival.url.lastPathComponent) {
                    if let best = arrival.choices.first {
                        Button(String(localized: "Move to \(FolderTrail.steps(of: best.url).joined(separator: " › "))")) {
                            sorting.move(arrival, to: best.url)
                        }
                        ForEach(arrival.choices.dropFirst().prefix(3)) { choice in
                            Button(String(localized: "Move to \(FolderTrail.steps(of: choice.url).joined(separator: " › "))")) {
                                sorting.move(arrival, to: choice.url)
                            }
                        }
                    }
                    Button(String(localized: "Another Folder…")) { openPage() }
                    Divider()
                    Button(String(localized: "Leave it where it is")) { sorting.dismiss(arrival) }
                }
            }
            if waiting.count > 6 {
                Button(String(localized: "All in Put Away…"), action: openPage)
            }
            Divider()
        }
    }
}
