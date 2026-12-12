if not cm or type(cm.is_multiplayer) ~= "function" then return end

local namespace = "@NAMESPACE@"
local unit_bundles = @UNITS@
local groups = @GROUPS@
local faction_always = @FACTION_ALWAYS@
local force_bundles = {}
local faction_bundles = {}

for bundle in pairs(faction_always) do faction_bundles[bundle] = true end
for _, bundle in pairs(unit_bundles) do force_bundles[bundle] = true end
for _, effect in pairs(groups) do
    local keys = effect.scope == "faction" and faction_bundles or force_bundles
    for _, bundle in pairs(effect.bundles) do keys[bundle] = true end
end

local function update_faction(faction)
    if faction:is_null_interface() or not faction:is_human() then return end
    local faction_best = {}
    local forces = faction:military_force_list()
    for index = 0, forces:num_items() - 1 do
        local force = forces:item_at(index)
        local units = force:unit_list()
        local wanted, force_best = {}, {}
        for i = 0, units:num_items() - 1 do
            local key = units:item_at(i):unit_key()
            local bundle = unit_bundles[key]
            if bundle then wanted[bundle] = true end
            for name, effect in pairs(groups) do
                local best = effect.scope == "faction" and faction_best or force_best
                local value = effect.values[key] or 0
                if value > (best[name] or 0) then best[name] = value end
            end
        end
        for name, value in pairs(force_best) do wanted[groups[name].bundles[value]] = true end
        local cqi = force:command_queue_index()
        for bundle in pairs(force_bundles) do
            local active = force:has_effect_bundle(bundle)
            if wanted[bundle] and not active then
                cm:apply_effect_bundle_to_force(bundle, cqi, 0)
            elseif active and not wanted[bundle] then
                cm:remove_effect_bundle_from_force(bundle, cqi)
            end
        end
    end
    local wanted = {}
    for name, value in pairs(faction_best) do wanted[groups[name].bundles[value]] = true end
    for bundle in pairs(faction_bundles) do
        local active = faction:has_effect_bundle(bundle)
        if (wanted[bundle] or faction_always[bundle]) and not active then
            cm:apply_effect_bundle(bundle, faction:name(), 0)
        elseif active and not wanted[bundle] and not faction_always[bundle] then
            cm:remove_effect_bundle(bundle, faction:name())
        end
    end
end

cm:add_first_tick_callback(function()
    if cm:is_multiplayer() ~= false then return end
    for _, key in ipairs(cm:get_human_factions()) do update_faction(cm:get_faction(key)) end
    core:add_listener(namespace.."TurnStart", "FactionTurnStart", true,
        function(context) update_faction(context:faction()) end, true)
    core:add_listener(namespace.."TurnEnd", "FactionTurnEnd",
        function(context) return context:faction():is_human() end,
        function(context) update_faction(context:faction()) end, true)
    core:add_listener(namespace.."Recruitment", "UnitTrained",
        function(context) return context:unit():faction():is_human() end,
        function(context) update_faction(context:unit():faction()) end, true)
    core:add_listener(namespace.."Battle", "CharacterCompletedBattle",
        function(context) return context:character():faction():is_human() end,
        function(context) update_faction(context:character():faction()) end, true)
end)
