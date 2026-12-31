import Foundation
import Vision
// Uso: leer_texto img1 img2 …  →  una línea por imagen: ruta<TAB>texto escrito en ella
for ruta in CommandLine.arguments.dropFirst() {
    let pedido = VNRecognizeTextRequest()
    pedido.recognitionLanguages = ["es-ES", "en-US"]
    pedido.usesLanguageCorrection = true
    try? VNImageRequestHandler(url: URL(fileURLWithPath: ruta)).perform([pedido])
    let texto = (pedido.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: " ")
    print("\(ruta)\t\(texto)")
}
