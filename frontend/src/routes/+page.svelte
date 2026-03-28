<script lang="ts">
  import { parseDocx, parsePdf, checkFormat, type ParsedDocument, type FormatRequirement, type FormatCheckResult } from '$lib/api';

  let formatFile = $state<File | null>(null);
  let paperFile = $state<File | null>(null);
  let formatDoc = $state<ParsedDocument | null>(null);
  let paperDoc = $state<ParsedDocument | null>(null);
  let isLoading = $state(false);
  let error = $state('');
  let checkResult = $state<FormatCheckResult | null>(null);

  // Format requirements
  let requirements = $state<FormatRequirement>({
    font_size_body: 12,
    line_spacing: 1.5,
    indent_first_line: 2,
    margin_top: 2.54,
    margin_bottom: 2.54,
    margin_left: 3.0,
    margin_right: 2.5
  });

  async function handleFormatFileSelect(e: Event) {
    const input = e.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;

    console.log("Format file selected:", file.name);
    isLoading = true;
    error = '';

    try {
      if (file.name.endsWith('.docx')) {
        console.log("Parsing docx...");
        formatDoc = await parseDocx(file);
        console.log("Format doc parsed:", formatDoc);
      } else if (file.name.endsWith('.pdf')) {
        formatDoc = await parsePdf(file);
      } else {
        error = '请选择 .docx 或 .pdf 文件';
      }
      formatFile = file;
    } catch (err) {
      console.error("Parse error:", err);
      error = `解析失败: ${err}`;
    } finally {
      isLoading = false;
    }
  }

  async function handlePaperFileSelect(e: Event) {
    const input = e.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;

    console.log("Paper file selected:", file.name);
    isLoading = true;
    error = '';

    try {
      if (file.name.endsWith('.docx')) {
        console.log("Parsing docx...");
        paperDoc = await parseDocx(file);
        console.log("Paper doc parsed:", paperDoc);
      } else if (file.name.endsWith('.pdf')) {
        paperDoc = await parsePdf(file);
      } else {
        error = '请选择 .docx 或 .pdf 文件';
      }
      paperFile = file;
    } catch (err) {
      console.error("Parse error:", err);
      error = `解析失败: ${err}`;
    } finally {
      isLoading = false;
    }
  }

  async function handleCheck() {
    if (!paperDoc || !formatDoc) {
      error = '请先选择论文文件';
      return;
    }

    isLoading = true;
    error = '';

    try {
      const extractedReqs = extractRequirements(formatDoc);
      const mergedReqs = { ...extractedReqs, ...requirements };

      checkResult = await checkFormat(paperDoc, mergedReqs);
    } catch (err) {
      error = `检查失败: ${err}`;
    } finally {
      isLoading = false;
    }
  }

  function extractRequirements(doc: ParsedDocument): FormatRequirement {
    const reqs: FormatRequirement = {};

    for (const para of doc.paragraphs) {
      const text = para.text.toLowerCase();

      if (text.includes('小四') || text.includes('12pt')) {
        reqs.font_size_body = 12;
      } else if (text.includes('五号') || text.includes('10.5')) {
        reqs.font_size_body = 10.5;
      }

      if (text.includes('1.5') || text.includes('倍行距')) {
        reqs.line_spacing = 1.5;
      } else if (text.includes('2.0') || text.includes('双倍')) {
        reqs.line_spacing = 2.0;
      }
    }

    return reqs;
  }
</script>

<main class="min-h-screen bg-gray-50 py-8 px-4">
  <div class="max-w-4xl mx-auto">
    <h1 class="text-3xl font-bold text-center text-gray-800 mb-8">
      论文格式检查器
    </h1>

    {#if error}
      <div class="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-4">
        {error}
      </div>
    {/if}

    <div class="grid md:grid-cols-2 gap-6 mb-6">
      <div class="bg-white rounded-lg shadow p-6">
        <h2 class="text-xl font-semibold mb-4">格式要求文件</h2>
        <input
          type="file"
          accept=".docx,.pdf"
          onchange={handleFormatFileSelect}
          class="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
        />
        {#if formatFile}
          <p class="mt-2 text-sm text-green-600">✓ 已选择: {formatFile.name}</p>
        {/if}
        {#if formatDoc}
          <div class="mt-4 text-sm text-gray-600">
            <p>段落数: {formatDoc.paragraphs.length}</p>
            <p>字数: {formatDoc.metadata.word_count}</p>
          </div>
        {/if}
      </div>

      <div class="bg-white rounded-lg shadow p-6">
        <h2 class="text-xl font-semibold mb-4">待检查论文</h2>
        <input
          type="file"
          accept=".docx,.pdf"
          onchange={handlePaperFileSelect}
          class="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
        />
        {#if paperFile}
          <p class="mt-2 text-sm text-green-600">✓ 已选择: {paperFile.name}</p>
        {/if}
        {#if paperDoc}
          <div class="mt-4 text-sm text-gray-600">
            <p>段落数: {paperDoc.paragraphs.length}</p>
            <p>字数: {paperDoc.metadata.word_count}</p>
          </div>
        {/if}
      </div>
    </div>

    <div class="text-center mb-6">
      <button
        onclick={handleCheck}
        disabled={!formatDoc || !paperDoc || isLoading}
        class="px-8 py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
      >
        {isLoading ? '检查中...' : '开始检查'}
      </button>
    </div>

    {#if checkResult}
      <div class="bg-white rounded-lg shadow p-6">
        <h2 class="text-xl font-semibold mb-4">检查结果</h2>

        <div class="grid grid-cols-4 gap-4 mb-6 text-center">
          <div class="bg-gray-100 rounded p-4">
            <p class="text-2xl font-bold">{checkResult.total_issues}</p>
            <p class="text-sm text-gray-600">问题总数</p>
          </div>
          <div class="bg-red-100 rounded p-4">
            <p class="text-2xl font-bold text-red-600">{checkResult.critical_count}</p>
            <p class="text-sm text-red-600">严重</p>
          </div>
          <div class="bg-yellow-100 rounded p-4">
            <p class="text-2xl font-bold text-yellow-600">{checkResult.major_count}</p>
            <p class="text-sm text-yellow-600">重要</p>
          </div>
          <div class="bg-blue-100 rounded p-4">
            <p class="text-2xl font-bold text-blue-600">{checkResult.minor_count}</p>
            <p class="text-sm text-blue-600">次要</p>
          </div>
        </div>

        {#if checkResult.issues.length > 0}
          <div class="space-y-4">
            {#each checkResult.issues as issue}
              <div class="border-l-4 {issue.severity === 'critical' ? 'border-red-500' : issue.severity === 'major' ? 'border-yellow-500' : 'border-blue-500'} bg-gray-50 p-4 rounded">
                <div class="flex justify-between items-start">
                  <div>
                    <p class="font-medium">段落 {issue.paragraph_index + 1}: {issue.issue_type}</p>
                    <p class="text-sm text-gray-600 mt-1">{issue.content_preview}</p>
                  </div>
                  <span class="px-2 py-1 text-xs rounded {issue.severity === 'critical' ? 'bg-red-200 text-red-800' : issue.severity === 'major' ? 'bg-yellow-200 text-yellow-800' : 'bg-blue-200 text-blue-800'}">
                    {issue.severity}
                  </span>
                </div>
                <div class="mt-2 text-sm">
                  <p>期望: <span class="text-green-600">{issue.expected}</span></p>
                  <p>实际: <span class="text-red-600">{issue.actual}</span></p>
                  <p class="mt-1 text-gray-600">建议: {issue.suggestion}</p>
                </div>
              </div>
            {/each}
          </div>
        {:else}
          <p class="text-center text-gray-600">未发现格式问题！</p>
        {/if}
      </div>
    {/if}
  </div>
</main>
