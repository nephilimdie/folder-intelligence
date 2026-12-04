import SwiftUI

/// The AI's answer set as prose: amounts, dates and counts are highlighted in the section's tint,
/// so the facts stand out while you read.
struct AnswerProse: View {
    let text: String
    var tint: Color = AppSection.search.tint

    var body: some View {
        Text(highlighted)
            .font(.system(size: 17))
            .lineSpacing(4)
            .foregroundStyle(Palette.ink)
            .textSelection(.enabled)
            .frame(maxWidth: 640, alignment: .leading)
            .fixedSize(horizontal: false, vertical: true)
    }

    private static let facts = try? NSRegularExpression(
        pattern: #"([0-9]{1,2}\s(gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]*(\s\d{4})?)|((\d[\d.,]*\d|\d)(\s?(€|EUR|euro|%|GB|MB|KB|file|foto|pagine))?)"#,
        options: [.caseInsensitive])

    private var highlighted: AttributedString {
        let options = AttributedString.MarkdownParsingOptions(interpretedSyntax: .inlineOnlyPreservingWhitespace)
        var out = (try? AttributedString(markdown: text, options: options)) ?? AttributedString(text)
        let plain = String(out.characters)
        guard let facts = Self.facts else { return out }
        for match in facts.matches(in: plain, range: NSRange(plain.startIndex..., in: plain)).reversed() {
            guard let range = Range(match.range, in: plain),
                  let lower = AttributedString.Index(range.lowerBound, within: out),
                  let upper = AttributedString.Index(range.upperBound, within: out) else { continue }
            out[lower..<upper].backgroundColor = tint.opacity(0.14)
            out[lower..<upper].font = .system(size: 17, weight: .semibold)
        }
        return out
    }
}
