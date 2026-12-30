<template>
  <span>
    {{ process.name
    }}<template v-if="process.gui_url">
      (<a
        :href="process.gui_url"
        target="_blank"
        rel="noopener noreferrer"
        @click.stop
        >{{ process.gui_name || "GUI" }}
        <v-tooltip
          v-if="process.gui_desc"
          activator="parent"
          location="end"
          :text="process.gui_desc"
        ></v-tooltip></a
      >)</template
    >
  </span>
</template>

<script setup>
defineProps({
  process: { type: Object, required: true },
});
</script>
