import SwiftUI

/// How far the face analysis is, why it is waiting, and a button to do it now.
struct FaceAnalysisStatus: View {
    @ObservedObject var store: PhotosStore

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            if store.analysisJob != nil {
                bar(String(localized: "Looking for faces in your photos"), store.analysis?.done, store.analysis?.total)
                Button(String(localized: "Stop"), action: store.stopAnalysis)
            } else if let work = store.background, work.phase == "people" {
                bar(work.label, work.done, work.total)
            } else if store.pending > 0 {
                Text(String(localized: "\(store.pending) photos still to look at."))
                    .font(.system(size: 13, weight: .semibold))
                    .foregroundStyle(Palette.ink)
                Text(waiting)
                    .font(.system(size: 12.5))
                    .foregroundStyle(Palette.muted)
                Button(String(localized: "Analyze now"), action: store.analyzeNow)
                    .buttonStyle(.borderedProminent)
                    .tint(Palette.ink)
                    .padding(.top, 2)
            }
        }
        .frame(maxWidth: 520, alignment: .leading)
    }

    /// Why it has not started on its own.
    private var waiting: String {
        if let work = store.background {
            return String(localized: "Right now: \(work.label). Faces come next, or now with “Analyze now”.")
        }
        switch store.waitingReason {
        case "battery": return String(localized: "Waiting for the Mac to be on power, or start now with “Analyze now”.")
        case "busy": return String(localized: "Waiting for the Mac to be less busy, or start now with “Analyze now”.")
        case "chat-active": return String(localized: "Waiting for a minute without you using the app, or start now with “Analyze now”.")
        case "off": return String(localized: "Automatic indexing is off: start with “Analyze now”.")
        default: return String(localized: "I look at them while the Mac is free, or now with “Analyze now”.")
        }
    }

    private func bar(_ label: String, _ done: Int?, _ total: Int?) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(label).font(.system(size: 13, weight: .semibold)).foregroundStyle(Palette.ink)
                Spacer()
                if let done, let total, total > 0 {
                    Text("\(done.formatted()) / \(total.formatted())")
                        .font(.system(size: 11.5, design: .monospaced))
                        .foregroundStyle(Palette.muted)
                }
            }
            if let done, let total, total > 0 {
                ProgressView(value: Double(done), total: Double(total)).tint(Palette.ink)
            } else {
                ProgressView().progressViewStyle(.linear).tint(Palette.ink)   // counting the photos
            }
        }
    }
}
