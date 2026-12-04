import AppKit
import SwiftUI

/// The app's colours: the Mac's own (labels, backgrounds, separators, in light and dark), plus one
/// tile colour per section that becomes the accent inside its page.
enum Palette {
    static let paper = Color(nsColor: .textBackgroundColor)            // the page
    static let ink = Color(nsColor: .labelColor)
    static let muted = Color(nsColor: .secondaryLabelColor)
    static let faint = Color(nsColor: .tertiaryLabelColor)
    static let hairline = Color(nsColor: .separatorColor)
    static let hover = Color.primary.opacity(0.05)
    static let chip = Color.primary.opacity(0.06)                      // a tag, a key, a count
    static let well = Color.primary.opacity(0.045)                      // behind previews
    static let card = Color(nsColor: .controlBackgroundColor)
    static let lifted = Color.accentColor.opacity(0.10)                 // the chosen row or card
    static let liftedEdge = Color.accentColor
    static let mark = Color.accentColor
    static let page = Color.white                                       // a document page in a preview

    /// A card's edge and its soft shadow (offset, blurred), the same everywhere.
    static let cardEdge = Color.primary.opacity(0.08)
    static let cardShadow = Color.black.opacity(0.06)
}
