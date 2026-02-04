[![Daily Dose of Data Science](https://substackcdn.com/image/fetch/$s_!heKx!,w_40,h_40,c_fill,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Fc5dc1fee-2d1e-4892-b219-4b96f6998ab5_288x288.png)](https://blog.dailydoseofds.com/)

# [Daily Dose of Data Science](https://blog.dailydoseofds.com/)

SubscribeSign in

Playback speed

1×

Share post

Share post at current time

Share from 0:00

0:00

/

0:00

2

## Building a Browser Automation Agent

...powered by 100% local stack.

[![Avi Chawla's avatar](https://substackcdn.com/image/fetch/$s_!fRqh!,w_36,h_36,c_fill,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Fa0dc0dc6-c4ff-4fe7-b467-bfb654e7dc6f_287x287.jpeg)](https://substack.com/@avichawla)

[Avi Chawla](https://substack.com/@avichawla)

Aug 11, 2025

2

Share

### [Get 10M Free GPT-5 Tokens to Build in Factory](https://app.factory.ai/?promo=qCh7RBk9Q7c3UBzSjmW5)

[![](https://substackcdn.com/image/fetch/$s_!Ndja!,w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Ffa34eddd-304c-4820-8c7f-4ab9296f0993_2358x1769.png)](https://app.factory.ai/?promo=qCh7RBk9Q7c3UBzSjmW5)

GPT-5 is now the default model in **[Factory](https://factory.ai/)**, which is found to be highly agentic, detail-oriented, and comprehensive, particularly when searching and planning.

Within **[Factory](https://factory.ai/)**, GPT-5 enables you to delegate software development tasks to Droids with confidence.

GPT-5 works best in Factory for:

- Complex refactoring

- Incident response

- Technical architecture design


The team is also offering 10M free tokens for folks to get started with GPT-5!

**[Redeem your 10M tokens to build production-grade software here →](https://app.factory.ai/?promo=qCh7RBk9Q7c3UBzSjmW5)**

[Get 10M free GPT-5 tokens](https://app.factory.ai/?promo=qCh7RBk9Q7c3UBzSjmW5)

_Thanks to FactoryAI for partnering today!_

* * *

### Building a Browser Automation Agent

The browser is still the most universal interface, with 4.3 billion pages visited every day!

The video above gives a quick demo of how we can completely automate it with a local stack:

- **[Stagehand](https://github.com/browserbase/stagehand-python)** open-source AI browser automation.

- CrewAI for orchestration.

- Ollama to run gpt-oss.


Let's build it!

System overview:

[![](https://substackcdn.com/image/fetch/$s_!N1ys!,w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F0a709a88-8707-48d4-8c0d-b7438e1a1093_800x697.gif)](https://substackcdn.com/image/fetch/$s_!N1ys!,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F0a709a88-8707-48d4-8c0d-b7438e1a1093_800x697.gif)

- The user enters an automation query.

- Planner Agent creates an automation plan.

- The Browser Automation Agent executes it using the Stagehand tool.

- The Response Agent generates a response.


Now, let's dive into the code!

#### Define LLM

We use three LLMs:

[![](https://substackcdn.com/image/fetch/$s_!ochd!,w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F3001dd24-b51f-4329-892b-5bee37eaa279_680x327.png)](https://substackcdn.com/image/fetch/$s_!ochd!,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F3001dd24-b51f-4329-892b-5bee37eaa279_680x327.png)

- Planner LLM: Creates a structured plan for an automation task.

- Automation LLM: Executes the plan using the Stagehand tool.

- Response LLM: Synthesizes final response.


#### Define Automation Planner Agent

The planner agent receives an automation task from the user and creates a structured layout for execution by the browser agent.

[![](https://substackcdn.com/image/fetch/$s_!mIi1!,w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F79fd954a-76be-4a30-a362-65d2706db762_680x538.png)](https://substackcdn.com/image/fetch/$s_!mIi1!,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F79fd954a-76be-4a30-a362-65d2706db762_680x538.png)

#### Define Stagehand Browser Tool

A custom CrewAI tool utilizes AI to interact with web pages.

It leverages Stagehand's computer-use agentic capabilities to autonomously navigate URLs, perform page actions, and extract data to answer questions.

[![](https://substackcdn.com/image/fetch/$s_!5TkZ!,w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F196a789b-0757-4a99-ae5b-d157aeea01aa_679x560.png)](https://substackcdn.com/image/fetch/$s_!5TkZ!,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F196a789b-0757-4a99-ae5b-d157aeea01aa_679x560.png)

#### Define Browser Automation Agent

Browser Automation Agent utilizes the aforementioned Stagehand tool for autonomous browser control and plan execution.

[![](https://substackcdn.com/image/fetch/$s_!nVxI!,w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Ff88265a2-6fd1-4260-b0ae-5859e56f8466_679x513.png)](https://substackcdn.com/image/fetch/$s_!nVxI!,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Ff88265a2-6fd1-4260-b0ae-5859e56f8466_679x513.png)

#### Define Response Synthesis Agent

Synthesis Agent acts as final quality control, refining output from the browser automation agent to generate a polished response.

[![](https://substackcdn.com/image/fetch/$s_!s2qw!,w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F9141e6d6-1834-43ba-901a-dcae6c64056c_680x460.png)](https://substackcdn.com/image/fetch/$s_!s2qw!,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F9141e6d6-1834-43ba-901a-dcae6c64056c_680x460.png)

#### Create CrewAI Agentic Flow

Finally, we connect our Agents within a workflow using CrewAI Flows.

[![](https://substackcdn.com/image/fetch/$s_!UnzP!,w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Fe166d013-9806-46fd-8d2f-da19c6c9b04f_680x564.png)](https://substackcdn.com/image/fetch/$s_!UnzP!,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Fe166d013-9806-46fd-8d2f-da19c6c9b04f_680x564.png)

Done!

Here’s our multi-agent browser automation workflow in action, where we asked it to find the top contributor on the Stagehand GitHub repo:

It initiated a local browser session, navigated the web page, and extracted the information.

**[You can find the Stagehand GitHub repo here →](https://github.com/browserbase/stagehand-python)**

**[You can find the code in the GitHub Repository →](https://github.com/patchy631/ai-engineering-hub/tree/main/web-browsing-agent)**

Thanks for reading!

* * *

### **P.S. For those wanting to develop “Industry ML” expertise:**

[![](https://substackcdn.com/image/fetch/$s_!cn8y!,w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F939bede7-b0de-4770-a3e9-34d39488e776_2733x1020.png)](https://substackcdn.com/image/fetch/$s_!cn8y!,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F939bede7-b0de-4770-a3e9-34d39488e776_2733x1020.png)

At the end of the day, all businesses care about _impact_. That’s it!

- Can you reduce costs?

- Drive revenue?

- Can you scale ML models?

- Predict trends before they happen?


We have discussed several other topics (with implementations) that align with such topics.

[Develop "Industry ML" Skills](https://www.dailydoseofds.com/membership)

Here are some of them:

- Learn everything about MCPs in this [​](https://www.dailydoseofds.com/model-context-protocol-crash-course-part-1/) **[crash course with 9 parts →](https://www.dailydoseofds.com/model-context-protocol-crash-course-part-1/)** [​](https://www.dailydoseofds.com/model-context-protocol-crash-course-part-1/)

- Learn how to build Agentic systems in **[a crash course with 14 parts](https://www.dailydoseofds.com/ai-agents-crash-course-part-1-with-implementation/)**.

- Learn how to build real-world RAG apps and evaluate and scale them in **[this crash course](https://www.dailydoseofds.com/a-crash-course-on-building-rag-systems-part-1-with-implementations/)**.


[![](https://substackcdn.com/image/fetch/$s_!bv9E!,w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Fcd9f458a-9e46-487b-b611-b512a7dc74d8_1782x1380.png)](https://substackcdn.com/image/fetch/$s_!bv9E!,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Fcd9f458a-9e46-487b-b611-b512a7dc74d8_1782x1380.png)

- Learn sophisticated graph architectures and how to train them on graph data.

- So many real-world NLP systems rely on pairwise context scoring. Learn scalable approaches **[here](https://www.dailydoseofds.com/bi-encoders-and-cross-encoders-for-sentence-pair-similarity-scoring-part-1/)**.

- Learn how to run large models on small devices using [​](https://www.dailydoseofds.com/quantization-optimize-ml-models-to-run-them-on-tiny-hardware/) **[Quantization techniques](https://www.dailydoseofds.com/quantization-optimize-ml-models-to-run-them-on-tiny-hardware/)**.

- Learn how to generate prediction intervals or sets with strong statistical guarantees for increasing trust using [​](https://www.dailydoseofds.com/conformal-predictions-build-confidence-in-your-ml-models-predictions/) **[Conformal Predictions](https://www.dailydoseofds.com/conformal-predictions-build-confidence-in-your-ml-models-predictions/)**.

- Learn how to identify causal relationships and answer business questions using causal inference in **[this crash course](https://www.dailydoseofds.com/a-crash-course-on-causality-part-1/)**.

- Learn how to scale and implement ML model training in this **[practical guide](https://www.dailydoseofds.com/how-to-scale-model-training/)**.

- Learn techniques to reliably **[test new models in production](https://www.dailydoseofds.com/5-must-know-ways-to-test-ml-models-in-production-implementation-included/)**.

- Learn how to build privacy-first ML systems using [​](https://www.dailydoseofds.com/federated-learning-a-critical-step-towards-privacy-preserving-machine-learning/) **[Federated Learning](https://www.dailydoseofds.com/federated-learning-a-critical-step-towards-privacy-preserving-machine-learning/)**.

- Learn 6 techniques with implementation to **[compress ML models](https://www.dailydoseofds.com/model-compression-a-critical-step-towards-efficient-machine-learning/)**.


All these resources will help you cultivate key skills that businesses and companies care about the most.

[![Mateus Machado's avatar](https://substackcdn.com/image/fetch/$s_!Tfxb!,w_32,h_32,c_fill,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack.com%2Fimg%2Favatars%2Forange.png)](https://substack.com/profile/50051377-mateus-machado)

2 Likes

#### Discussion about this video

CommentsRestacks

![User's avatar](https://substackcdn.com/image/fetch/$s_!TnFC!,w_32,h_32,c_fill,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack.com%2Fimg%2Favatars%2Fdefault-light.png)

[![Daily Dose of Data Science](https://substackcdn.com/image/fetch/$s_!heKx!,w_96,h_96,c_fill,f_auto,q_auto:good,fl_progressive:steep,g_auto/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Fc5dc1fee-2d1e-4892-b219-4b96f6998ab5_288x288.png)](https://blog.dailydoseofds.com/)

Daily Dose of Data Science

Subscribe

Authors

[![Avi Chawla's avatar](https://substackcdn.com/image/fetch/$s_!fRqh!,w_32,h_32,c_fill,f_auto,q_auto:good,fl_progressive:steep/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Fa0dc0dc6-c4ff-4fe7-b467-bfb654e7dc6f_287x287.jpeg)](https://substack.com/@avichawla?utm_source=author-byline-face-podcast)

Avi Chawla

Recent Posts

![](https://substackcdn.com/image/fetch/$s_!Mqky!,w_150,h_150,c_fill,f_auto,q_auto:good,fl_progressive:steep,g_center/https%3A%2F%2Fsubstack-video.s3.amazonaws.com%2Fvideo_upload%2Fpost%2F186647122%2Fceb91850-efa5-4288-8c31-e9e83be35115%2Ftranscoded-00001.png)

23 hrs ago•[Avi Chawla](https://substack.com/@avichawla)

![](https://substackcdn.com/image/fetch/$s_!qc66!,w_150,h_150,c_fill,f_auto,q_auto:good,fl_progressive:steep,g_center/https%3A%2F%2Fsubstack-video.s3.amazonaws.com%2Fvideo_upload%2Fpost%2F186118288%2F97245cda-1a45-4e93-807f-63bbccfae87c%2Ftranscoded-00001.png)

[Build Agents That Can Learn Like Humans](https://blog.dailydoseofds.com/p/build-agents-that-can-learn-like)

Jan 28•[Avi Chawla](https://substack.com/@avichawla)

![](https://substackcdn.com/image/fetch/$s_!JGne!,w_150,h_150,c_fill,f_auto,q_auto:good,fl_progressive:steep,g_center/https%3A%2F%2Fsubstack-video.s3.amazonaws.com%2Fvideo_upload%2Fpost%2F182530695%2Fb465f507-a2ed-43b9-8057-c72c86345591%2Ftranscoded-00001.png)

[\[Hands-on\] Deploy and Run LLMs on your Phone!](https://blog.dailydoseofds.com/p/hands-on-deploy-and-run-llms-on-your)

Dec 24, 2025•[Avi Chawla](https://substack.com/@avichawla)

![](https://substackcdn.com/image/fetch/$s_!jHnP!,w_150,h_150,c_fill,f_auto,q_auto:good,fl_progressive:steep,g_center/https%3A%2F%2Fsubstack-video.s3.amazonaws.com%2Fvideo_upload%2Fpost%2F182010115%2Ff235c1a8-04c0-42e3-beb6-d3fa1fd6fba5%2Ftranscoded-00001.png)

[Build a Database Memory Agent with MongoDB and Voyage](https://blog.dailydoseofds.com/p/build-a-database-memory-agent-with)

Dec 19, 2025•[Avi Chawla](https://substack.com/@avichawla)

![](https://substackcdn.com/image/fetch/$s_!Pkxo!,w_150,h_150,c_fill,f_auto,q_auto:good,fl_progressive:steep,g_center/https%3A%2F%2Fsubstack-video.s3.amazonaws.com%2Fvideo_upload%2Fpost%2F181721021%2F133cf85f-ef7f-4aca-b81d-96ec55173884%2Ftranscoded-00001.png)

[​Build a Stock Market Research Agentic Workflow​](https://blog.dailydoseofds.com/p/build-a-stock-market-research-agentic)

Dec 15, 2025•[Avi Chawla](https://substack.com/@avichawla)

![](https://substackcdn.com/image/fetch/$s_!MfK8!,w_150,h_150,c_fill,f_auto,q_auto:good,fl_progressive:steep,g_center/https%3A%2F%2Fsubstack-video.s3.amazonaws.com%2Fvideo_upload%2Fpost%2F181074441%2F1cc5aadb-353e-4701-89e4-1a32fb59e5cc%2Ftranscoded-00001.png)

[\[Hands-on\] Build Your Own AI Avatar With Human-like Memory](https://blog.dailydoseofds.com/p/hands-on-build-your-own-ai-avatar)

Dec 8, 2025•[Avi Chawla](https://substack.com/@avichawla)

![](https://substackcdn.com/image/fetch/$s_!uweW!,w_150,h_150,c_fill,f_auto,q_auto:good,fl_progressive:steep,g_center/https%3A%2F%2Fsubstack-video.s3.amazonaws.com%2Fvideo_upload%2Fpost%2F178728406%2F279e585c-8fe9-4091-b48d-f3feaf387118%2Ftranscoded-00001.png)

[\[Hands-on\] Build a Real-time Federated Data Engine for Agents](https://blog.dailydoseofds.com/p/hands-on-build-a-real-time-federated)

Nov 12, 2025•[Avi Chawla](https://substack.com/@avichawla)

![](https://substackcdn.com/image/fetch/$s_!4PYe!,w_150,h_150,c_fill,f_auto,q_auto:good,fl_progressive:steep,g_center/https%3A%2F%2Fsubstack-video.s3.amazonaws.com%2Fvideo_upload%2Fpost%2F177507444%2F6fa0a9d0-abf6-42c3-8339-a5587702f075%2Ftranscoded-00001.png)

[Context Engineering in Claude Skills is GENIUS!](https://blog.dailydoseofds.com/p/context-engineering-in-claude-skills)

Oct 29, 2025•[Avi Chawla](https://substack.com/@avichawla)

### Ready for more?

Subscribe