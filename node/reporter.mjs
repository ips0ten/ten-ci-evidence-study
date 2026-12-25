export default async function* (source) {
 for await (const e of source) yield JSON.stringify(e)+'\n';
}
