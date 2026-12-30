# Assistant

An AI model beside the tabs that works with your API: it looks at your saved requests, sends requests after you allow them, explains responses and writes new requests. Issue: #91.
The same without a window is `vectra-cli ask`, see [Ask an AI model](ask.md). An agent of your own can use Vectra too, see [Command line and AI agents](cli.md).

## Try it

You need a key of Anthropic, OpenAI or a similar service, or a model on this computer, such as with Ollama. Open a workspace with a saved request and a secret variable.

| Step | What you should see |
|---|---|
| 1. Press **Assistant** at the left, or Ctrl+I (Cmd+I on a Mac) | A panel that says it is off until you add a provider |
| 2. Press **Add a provider**, pick one, type the model and the key, press **Save** | The question field, with the model and address below it |
| 3. Ask "Which requests do I have?" and press Enter | **Show list**, then an answer. **Show list** opens what the model got |
| 4. Ask it to send one of them | A box with the method, address, headers and body. Nothing is sent yet, and **Allow?** is at the left |
| 5. Press **Don't send** | The model says that you didn't allow it |
| 6. Ask again, and press **Allow this site**. Then ask for another request to the same site | The second one is sent without a question. After you open another folder, it asks again |
| 7. Ask it to send a DELETE to that site | It asks, and doesn't offer to allow the site |
| 8. Send a request yourself, tick **Attach the response**, and ask what it means | The question says what went with it, and the answer is about that response |
| 9. Ask for a request with a test in it, and press **Open in a new tab**. Press **Send** there | A new tab. Vectra asks about the script before it runs |
| 10. Ask something long, and press **Cancel** | It stops at once. The next question works |
| 11. Ask for the value of your secret variable | It only knows the name |
| 12. Press **Provider**, change the address and leave the key empty, press **Save** | You have to type the key again |

It passes when every step matches. For the keyboard, do steps 1 to 6 with Tab, Enter and Space only.

## What goes to the provider

- Your questions, the responses that you attach, and what the tools give back. The panel shows all of it. Each request also has fixed instructions and the list of tools, from `vectra/agent/toolbox.blood`.
- Values of secret variables are replaced by their names, in all of these. This covers the secrets of the open workspace, of the ones that you
  used before since Vectra started, values that you changed, and values that a script gave to a secret variable. It also covers how other programs write them, such as in JSON, HTML, URLs and
  base64. A secret that you wrote straight into a request isn't known as one.
- Cookies that an attached response sets are left out. The provider doesn't get your cookies either, and can't leave any.
- Only the first 100,000 bytes of a response.

## What the model can't do

- Send anything that you didn't see, unless you allowed its site. This holds for saved requests, runs and gRPC too, because all tools share one connection to the network. Redirects aren't followed.
- Reach another site with a permission: `http` and `https`, and each port, are different sites. A `Host` header, an unusual address, or a request that doesn't check the certificate asks each time.
- Delete with a permission. This holds for the method DELETE, and for the usual ways to put it into a POST: the header `X-HTTP-Method-Override` and its relatives, and a field `_method`.
- Hide what it sends. The box says how many headers there are and how large the body is, above the part that scrolls. Characters that nobody can see are shown as `�`, and secrets by their names. It also says which hosts see your [client certificate](client-certificates.md), and a permission for a site
  counts only for a certificate that was in the box.
  `Authorization`, `Proxy-Authorization` and `Cookie` have only their size.
- Run scripts, send files, use your cookies, or change your collections.
- Give itself permission with text from a server or a file.

A click within 0.4 seconds after a question appears doesn't count, because it could be meant for the question before.

## Checked

- Automated tests: each permission and its limits, requests that try to hide something in the box, secrets in a question, a response and a tool's result, also after another folder was opened, the key and its address, a written request, and Cancel while the provider or you are awaited, each within 200 ms.
- Pictures in both themes, also in a small window.
- **Not checked:** a real provider, the steps above by a person (a script did them in the installed program), only the keyboard, a screen reader, macOS and Windows.

## Known problems

- The newest question is at the top, because Blood's `ui` has no command to scroll to the end.
- The answer comes in one piece. It isn't shown while the model writes it.
- The key can be read while you type it. It is saved as plain text in a private file, `assistant.json`, in Vectra's settings folder.
- The question field has one line. Chats aren't kept after Vectra closes.
- Answers are plain text, so marks such as `**` are shown as they are.
- A permission for a site is for everything there except deleting. An API that deletes with a plain POST, such as with GraphQL, doesn't ask again.
- The box shows the message of a gRPC call as it goes over the network, so often only its size. **Show grpc** has the text after the call.
- A request that the model wrote for you can have the name of a secret variable and any address. Vectra [asks](secrets-and-hosts.md) before the value goes there.
- A model that already has the right guess of a secret can find out that it is right, because the answer has the name in its place.
- In a run, each request to a site that you didn't allow asks for itself.

## Where it lives

`vectra-app/assistant/`: `approvals.blood` asks for permission, `assistant_worker.blood` talks to the model on its own thread, and `panel.blood` is what you see. The tools are in `vectra/agent/`.
