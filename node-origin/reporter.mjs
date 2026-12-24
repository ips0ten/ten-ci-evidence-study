export default async function* (source) {
  for await (const event of source) yield JSON.stringify(event) + '\n';
}
