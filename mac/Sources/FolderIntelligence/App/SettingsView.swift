import SwiftUI

/// Settings: the shortcut, open at login, and the engine (status, command, log).
struct SettingsView: View {
    @ObservedObject var store: SearchStore
    @ObservedObject var preferences: Preferences

    @State private var openAtLogin = LoginItem.isEnabled
    @State private var enginePath = UserDefaults.standard.string(forKey: EngineLocator.defaultsKey) ?? ""

    var body: some View {
        Form {
            Section {
                Picker(String(localized: "Shortcut"), selection: $preferences.shortcut) {
                    ForEach(Shortcut.allCases) { Text($0.label).tag($0) }
                }
                if !preferences.shortcutAvailable {
                    Text(String(localized: "Another app already uses this shortcut. Choose a different one."))
                        .font(.callout)
                        .foregroundStyle(.orange)
                }
                Toggle(String(localized: "Show in the Dock"), isOn: $preferences.showInDock)
                Toggle(String(localized: "Open at login"), isOn: $openAtLogin)
                    .onChange(of: openAtLogin) { _, enabled in
                        LoginItem.set(enabled)
                        openAtLogin = LoginItem.isEnabled
                    }
            }
            Section(String(localized: "AI model")) {
                Picker(String(localized: "Understands requests"), selection: Binding(
                    get: { store.chatModel }, set: { store.setModel($0) })) {
                    ForEach(store.modelChoices, id: \.self) { Text(ModelLabel.of($0)).tag($0) }
                }
                .disabled(store.modelChoices.isEmpty)
                Text(String(localized: "Loaded when you open the search, freed after 3 idle minutes. The terminal chat uses the same choice."))
                    .font(.callout)
                    .foregroundStyle(.secondary)
            }
            Section(String(localized: "Engine")) {
                LabeledContent(String(localized: "Status"), value: store.statusText)
                if !store.version.isEmpty {
                    LabeledContent(String(localized: "Version"), value: store.version)
                }
                TextField(String(localized: "Command"), text: $enginePath,
                          prompt: Text(EngineLocator.bakedCommand ?? "folder-intelligence"))
                    .onSubmit(saveEnginePath)
                HStack {
                    Button(String(localized: "Restart engine")) {
                        saveEnginePath()
                        store.restartEngine()
                    }
                    Button(String(localized: "Show log in Finder")) {
                        NSWorkspace.shared.activateFileViewerSelecting([EngineLocator.logURL])
                    }
                }
                Text(String(localized: "The engine runs on this Mac as a child of the app: no network port, the index stays encrypted."))
                    .font(.callout)
                    .foregroundStyle(.secondary)
            }
        }
        .formStyle(.grouped)
        .frame(width: 500)
        .onAppear { NSApp.activate(ignoringOtherApps: true) }
    }

    private func saveEnginePath() {
        let trimmed = enginePath.trimmingCharacters(in: .whitespaces)
        UserDefaults.standard.set(trimmed.isEmpty ? nil : trimmed, forKey: EngineLocator.defaultsKey)
    }
}
