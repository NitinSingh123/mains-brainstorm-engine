import Foundation
import PDFKit
import Vision
import NaturalLanguage

func output(_ value: Any) throws {
    let bytes = try JSONSerialization.data(withJSONObject: value)
    FileHandle.standardOutput.write(bytes)
}
func scan(_ page: PDFPage) throws -> String {
    let image = page.thumbnail(of: NSSize(width: 1800, height: 2300), for: .cropBox)
    guard let bitmap = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else { return "" }
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = ["en-US"]
    try VNImageRequestHandler(cgImage: bitmap, options: [:]).perform([request])
    return (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: "\n")
}
let args = CommandLine.arguments
if args[1] == "vectors" {
    guard let embed = NLEmbedding.wordEmbedding(for: .english) else { exit(2) }
    var result = [[Double]]()
    while let line = readLine() {
        var sum = [Double](repeating: 0, count: embed.dimension)
        for word in line.split(separator: " ") {
            if let v = embed.vector(for: String(word)) {
                for i in sum.indices { sum[i] += v[i] }
            }
        }
        let length = max(0.00001, sqrt(sum.reduce(0) { $0 + $1 * $1 }))
        result.append(sum.map { ($0 / length * 100000).rounded() / 100000 })
    }
    try output(result)
} else {
    let data = FileHandle.standardInput.readDataToEndOfFile()
    guard let pdf = PDFDocument(data: data), !pdf.isLocked, (1...600).contains(pdf.pageCount) else { exit(1) }
    if args[1] == "scan" {
        guard let n = Int(args[2]), n > 0, n <= pdf.pageCount, let page = pdf.page(at: n-1) else { exit(1) }
        try output([try scan(page)])
    } else {
        try output((0..<pdf.pageCount).map { pdf.page(at: $0)?.string ?? "" })
    }
}
