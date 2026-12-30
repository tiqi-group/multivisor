<template>
  <span class="circus-title" :class="{ 'circus-title--stacked': stacked }">
    <span>{{ process.name }}</span>
    <a
      v-if="process.gui_url"
      :href="process.gui_url"
      target="_blank"
      rel="noopener noreferrer"
      @click.stop
    >
      {{ process.gui_name || "GUI" }}
      <v-tooltip
        v-if="process.gui_desc"
        activator="parent"
        location="end"
        :text="process.gui_desc"
      ></v-tooltip>
    </a>
  </span>
</template>

<script setup>
defineProps({
  process: { type: Object, required: true },
  stacked: Boolean,
});
</script>

<style scoped>
.circus-title {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.125rem 0.5rem;
  white-space: normal;
  overflow-wrap: anywhere;
}

.circus-title--stacked {
  flex-direction: column;
  align-items: flex-start;
}

.circus-title a {
  font-size: 0.875em;
  line-height: 1.25;
}
</style>
