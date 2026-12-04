import Foundation

/// Which arrived files the pop-up shows: added when their proposal is ready, removed when you decide
/// (move, leave) or close the pop-up. They stay on the Put Away page either way.
final class ArrivalToastModel: ObservableObject {
    @Published var ids: [UUID] = []
}
