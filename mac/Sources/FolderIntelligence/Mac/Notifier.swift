import Foundation
import UserNotifications

/// Notifications: a long request finished while the panel is closed (clicking reopens it), or a new
/// file in a watched folder has a proposal (clicking opens the tray; "Move" moves it there).
final class Notifier: NSObject, UNUserNotificationCenterDelegate {
    static let minimumSeconds = 8.0
    private static let arrivalCategory = "arrival"
    private static let moveAction = "move"

    var onOpen: () -> Void = {}
    /// A file's notification: (the file on the tray, true when "Move" was pressed).
    var onArrival: (UUID, Bool) -> Void = { _, _ in }

    func setup() {
        let center = UNUserNotificationCenter.current()
        center.delegate = self
        let move = UNNotificationAction(identifier: Self.moveAction,
                                        title: String(localized: "Move to the Proposed Folder"), options: [])
        center.setNotificationCategories([UNNotificationCategory(identifier: Self.arrivalCategory, actions: [move],
                                                                 intentIdentifiers: [], options: [])])
    }

    func post(title: String, body: String, arrival: UUID? = nil) {
        let center = UNUserNotificationCenter.current()
        center.requestAuthorization(options: [.alert, .sound]) { granted, _ in
            guard granted else { return }
            let content = UNMutableNotificationContent()
            content.title = title
            content.body = body
            if let arrival {
                content.categoryIdentifier = Self.arrivalCategory
                content.userInfo = ["arrival": arrival.uuidString]
            }
            center.add(UNNotificationRequest(identifier: UUID().uuidString, content: content, trigger: nil))
        }
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                withCompletionHandler completionHandler: @escaping () -> Void) {
        let arrival = (response.notification.request.content.userInfo["arrival"] as? String).flatMap { UUID(uuidString: $0) }
        let move = response.actionIdentifier == Self.moveAction
        DispatchQueue.main.async {
            if let arrival { self.onArrival(arrival, move) } else { self.onOpen() }
        }
        completionHandler()
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
                                withCompletionHandler completionHandler:
                                @escaping (UNNotificationPresentationOptions) -> Void) {
        completionHandler([.banner])
    }
}
