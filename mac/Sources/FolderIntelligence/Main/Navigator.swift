import Foundation

/// Which page the window shows.
final class Navigator: ObservableObject {
    @Published var section: AppSection = .search
}
