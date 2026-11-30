/** PCM16 little-endian after epoch, run UUID and sequence in network byte order. */
export function decodeSpeechFrame(
  data: ArrayBuffer,
  epoch: number,
  runId: string,
  sequence: number,
): Float32Array | null {
  if (
    data.byteLength < 26 ||
    data.byteLength > 3224 ||
    (data.byteLength - 24) % 2
  )
    return null;
  const view = new DataView(data);
  if (view.getUint32(0) !== epoch || view.getUint32(20) !== sequence)
    return null;
  const hex = Array.from(new Uint8Array(data, 4, 16), (value) =>
    value.toString(16).padStart(2, "0"),
  ).join("");
  const id = `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  if (id !== runId) return null;
  const pcm = new Float32Array((data.byteLength - 24) / 2);
  for (let i = 0; i < pcm.length; i++)
    pcm[i] = view.getInt16(24 + i * 2, true) / 32768;
  return pcm;
}
